import pygame

from Modelos.graph.bridge import Bridge
from Modelos.units.soldier import SOLDIER_STATS


class InspectionView:
    def __init__(self, ui, combat):
        self.ui = ui
        self.combat = combat
        self.offset = 0
        self.max_offset = 0

    def planning(self, scenario):
        plan = scenario.defense_plan
        config = scenario.configuration
        total = sum(edge.length for edge in scenario.maze_graph.get_edges())
        covered = plan.get_total_coverage(scenario.maze_graph)
        route = scenario.initial_convoy_route
        lines = [
            'DEFENSE PLAN (initial)',
            f'K: {config.max_towers} | D0: {config.reference_time:g} s',
            f'Alpha: {config.alpha:g} | Beta: {config.beta:g}',
            f'MST weight: {plan.get_mst_total_weight():.2f} s',
            'MST edges: ' + ', '.join(edge.id for edge in plan.mst_edges),
            f'Coverage: {covered:g}/{total:g} m ({100 * covered / total if total else 0:.1f}%)',
            'Watched: ' + (', '.join(sorted(plan.get_covered_corridors())) or 'none'),
            'Towers in selection order: ' + (', '.join(scenario.towers) or 'none'),
            'Stop: ' + plan.stop_reason,
            'Initial Dijkstra: ' + ' -> '.join(v.id for v in route.get_vertices()),
            f'Initial travel time: {route.total_cost:.2f} s', '',
            'DT: walking time from base along the MST.',
            'C: newly watched corridor length; RV: surveillance radius.',
            'S = C / (1 + DT / D0). D0 balances coverage and access.',
            'Alpha: danger penalty; Beta: height range factor.', '',
            'TREE DISTANCES AND CANDIDATES',
        ]
        for position in scenario.elevated_graph.get_vertices():
            distance = plan.get_distance(position.id)
            if distance is None:
                lines.append(f'{position.id}: unreachable on foot')
            else:
                lines.append(f'{position.id}: {distance:g} s | {"selected" if position.id in scenario.towers else "not selected" if position.is_candidate() else position.position_type.value}')
            if position.is_candidate():
                lines.append(f'  RV {position.surveillance_radius:g} m | z {position.height:g} m')
        for index, round_data in enumerate(plan.selection_rounds, 1):
            lines.extend(['', f'ROUND {index} - chosen: {round_data["selected"] or "none"}'])
            for row in round_data['evaluations']:
                lines.append(f'{row["id"]}: C={row["new_length"]:g} m, DT={row["distance"]:g} s, S={row["score"]:.3f}')
                lines.append('  New corridors: ' + (', '.join(row['new_corridors']) or 'none'))
        lines.append('Tie: highest score, shortest tree distance, then ID.')
        return lines

    def details(self, scenario, position_id):
        lines = ['POSITION INSPECTION (click a map vertex)']
        position = scenario.elevated_graph.get_vertex(position_id)
        if position is not None:
            lines.append(f'{position.id} | {position.position_type.value} | ({position.x:g}, {position.y:g})')
            if position.is_candidate():
                lines.append(f'Height: {position.height:g} m | RV: {position.surveillance_radius:g} m')
            tower = scenario.get_tower(position.id)
            if tower is not None:
                lines.append('Watched corridors: ' + (', '.join(sorted(scenario.defense_plan.corridors_by_tower.get(tower.id, set()))) or 'none'))
                lines.append(f'Occupied {tower.occupant_count()}/3 | Reserved {tower.reservation_count()} | Free {tower.get_available_capacity()}')
                for soldier in tower.occupants.values():
                    radius = self.combat.effective_range(scenario, soldier, tower)
                    lines.append(f'{soldier.id} {soldier.soldier_type.value}: range {radius:.2f} m')
                for id, operation in tower.reservations.items():
                    lines.append(f'Reserved: {id} ({operation})')
            else:
                lines.append('No active tower here. Stationed soldiers cannot attack.')
            lines.append('Connected roads and bridges:')
            for edge in position.get_adjacencies():
                walk = edge.walking_time if edge.walking_time is not None else '-'
                moto = edge.motorcycle_time if edge.motorcycle_time is not None else '-'
                lines.append(f'  {edge.id} -> {edge.get_neighbor(position).id}: walk {walk}s / moto {moto}s | {"open" if edge.enabled else "closed"}')
            for soldier in scenario.get_soldiers_at(position.id):
                lines.append(f'{soldier.id}: {soldier.soldier_type.value} | {soldier.state.value}')
        else:
            lines.append('Select an elevated vertex.')
        lines.extend(['', 'ALL TOWERS'])
        for tower in scenario.towers.values():
            lines.append(f'{tower.id}: {tower.occupant_count()} in / {tower.reservation_count()} reserved / {tower.get_available_capacity()} free')
            for soldier in tower.occupants.values():
                lines.append(f'  {soldier.id} {soldier.soldier_type.value} | range {self.combat.effective_range(scenario, soldier, tower):.2f} m')
        lines.extend(['', 'SOLDIER RESOURCES'])
        for soldier in scenario.soldiers.values():
            lines.append(f'{soldier.id} | {soldier.soldier_type.value} | {soldier.state.value} | {soldier.position.id if soldier.position else "moving"}')
        lines.extend(['', 'BRIDGES AND REPAIRS'])
        now = scenario.clock.current_time
        for bridge in scenario.elevated_graph.get_edges():
            if not isinstance(bridge, Bridge):
                continue
            lines.append(f'{bridge.id}: {bridge.current_resistance}/{bridge.max_resistance} | {"open" if bridge.enabled else "closed"}')
            lines.append(f'  Needs {bridge.required_workers} workers for {bridge.reconstruction_time:g} s')
            for repair in scenario.reconstructions.values():
                if repair.bridge is bridge and repair.state.value != 'finished':
                    remaining = repair.get_remaining_time(now)
                    lines.append(f'  {repair.state.value} | {remaining:.2f} s left' if remaining is not None else '  Pending: waiting for workers')
                    lines.append('  Workers: ' + (', '.join(s.id for s in repair.workers) or 'none'))
        lines.extend(['', 'HELICOPTERS'])
        for helicopter in scenario.helicopters.values():
            lines.append(f'{helicopter.id}: {helicopter.get_remaining_uses()}/{helicopter.max_uses} uses | cost {helicopter.cost} | speed {helicopter.speed:g}')
            lines.append('  ' + ('Available' if helicopter.is_available() else 'Unavailable') + ' | ' + (helicopter.position.id if helicopter.position else 'in flight'))
        for flight in scenario.get_active_flights():
            lines.append(f'{flight.id} ({flight.helicopter.id}): {flight.state.value} | {flight.passenger_count()}/4 onboard')
            lines.append('  Passengers: ' + (', '.join(s.id for s in flight.get_passengers()) or 'none'))
            if flight.current_segment:
                segment = flight.current_segment
                lines.append(f'  {segment.origin.id} -> {segment.destination.id} | {segment.get_remaining_time(now):.2f} s left')
        lines.extend(['', 'GROUND TRANSFERS (active and completed)'])
        for transfer in scenario.transfers.values():
            lines.append(f'{transfer.id}: {transfer.medium.value} | {transfer.state.value} | destination {transfer.destination.id}')
            lines.append('  Soldiers: ' + ', '.join(s.id for s in transfer.soldiers))
            vertices = [transfer.origin]
            for edge in transfer.completed_edges:
                vertices.append(edge.get_neighbor(vertices[-1]))
            lines.append('  Travelled: ' + ' -> '.join(v.id for v in vertices))
            lines.append('  Completed edges: ' + (', '.join(e.id for e in transfer.completed_edges) or 'none'))
            if transfer.route:
                lines.append('  Planned: ' + ' -> '.join(v.id for v in transfer.route.get_vertices()))
                lines.append('  Edges: ' + ', '.join(e.id for e in transfer.route.edges))
                lines.append('  Remaining edges: ' + (', '.join(e.id for e in transfer.route.edges[transfer.next_edge_index:]) or 'none'))
                lines.append(f'  Planned cost: {transfer.route.total_cost:.2f} s')
            if transfer.current_segment:
                segment = transfer.current_segment
                lines.append(f'  Crossing {segment.edge.id}: {segment.origin.id} -> {segment.destination.id} | {segment.get_remaining_time(now):.2f} s left')
            elif transfer.is_stopped():
                lines.append(f'  Waiting at {transfer.current_vertex.id}: no valid route')
        lines.extend(['', 'CONVOY UNITS'])
        for enemy in scenario.convoy.units.values():
            lines.append(f'{enemy.id}: {enemy.current_resistance}/{enemy.get_max_resistance()} HP | reward {enemy.get_reward()}' + (' (paid)' if enemy.reward_claimed else ''))
        lines.extend(['', 'SOLDIER STATS (cost / damage / range / attacks per s)'])
        for soldier_type, stats in SOLDIER_STATS.items():
            lines.append(f'{soldier_type.value}: ' + ' / '.join(str(value) for value in stats))
        return lines

    def navigation(self, scenario, convoy_service):
        lines = ['DIJKSTRA - LAST ROUTE DECISION']
        if convoy_service.last_scenario is not scenario or convoy_service.last_decision is None:
            route = scenario.initial_convoy_route
            lines.extend(['Initial route (no active defenses):',
                          ' -> '.join(v.id for v in route.get_vertices()),
                          f'Cost: {route.total_cost:.2f} s',
                          'Dynamic weights will appear when the game starts.'])
            return lines
        decision = convoy_service.last_decision
        lines.extend([
            f'Calculated at {decision["time"]:.2f} s',
            f'From {decision["origin"]} | Previous: {decision["previous"] or "none"}',
            f'Alpha: {decision["alpha"]:g}',
            decision['reason'], '',
        ])
        for label, route in [('Unrestricted', decision['original']), ('Selected', decision['selected'])]:
            if route is not None:
                travel_time = sum(edge.get_travel_time() for edge in route.edges)
                lines.append(label + ': ' + ' -> '.join(v.id for v in route.get_vertices()))
                lines.append(f'  Dynamic cost: {route.total_cost:.2f} | Real time: {travel_time:.2f} s')
        lines.extend(['', 'CORRIDORS (time / potential HP / cost)'])
        for id, (time, danger, cost) in decision['weights'].items():
            edge = scenario.maze_graph.get_edge(id)
            lines.append(f'{id} ({edge.vertex_a.id}-{edge.vertex_b.id}): {time:.2f} / {danger:.2f} / {cost:.2f}')
        lines.extend(['', 'Cost = time + alpha * potential damage.',
                      'Only the first edge is travelled before recalculation.',
                      'Weights do not change the physical speed.'])
        return lines

    def history(self, scenario):
        return ['EVENT HISTORY (newest first)'] + [f'{time:.2f}s | {message}' for time, message in reversed(scenario.history)]

    def draw(self, screen, rect, lines):
        pygame.draw.rect(screen, (23, 40, 49), rect)
        wrapped = []
        for line in lines:
            wrapped.extend(self.ui.wrap(line, rect.width - 24))
        visible = max(1, (rect.height - 40) // 20)
        self.max_offset = max(0, len(wrapped) - visible)
        self.offset = min(self.offset, self.max_offset)
        previous = screen.get_clip()
        screen.set_clip(rect.clip(previous))
        for index, line in enumerate(wrapped[self.offset:self.offset + visible]):
            self.ui.text(screen, line, (rect.x + 10, rect.y + 10 + index * 20), font=self.ui.small)
        self.ui.text(screen, f'Scroll | {self.offset + 1}-{min(len(wrapped), self.offset + visible)} / {len(wrapped)}', (rect.x + 10, rect.bottom - 22), (145, 188, 196), self.ui.small)
        screen.set_clip(previous)

    def scroll(self, amount):
        self.offset = max(0, min(self.max_offset, self.offset + amount))
