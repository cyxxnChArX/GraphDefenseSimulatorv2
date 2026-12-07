import pygame
from math import hypot

from Vista.map_geometry import MapGeometry

from Modelos.enums.ground_medium import GroundMedium
from Modelos.enums.soldier_type import SoldierType
from Modelos.graph.bridge import Bridge


class MapView:
    def __init__(self, area):
        self.area = pygame.Rect(area)
        self.label_font = pygame.font.Font(None, 19)
        self.show_coverage = True
        self.show_ranges = True
        self.show_mst = True
        self.show_routes = True
        self.show_labels = True
        self.geometry = MapGeometry()
        self.offsets = {}
        self.labels = []
        self.full_ranges = []
        self.range_colors = {
            SoldierType.INFANTRY: (110, 235, 160),
            SoldierType.SNIPER: (130, 165, 255),
            SoldierType.ARTILLERY: (245, 145, 215),
        }

    def fit(self, scenario):
        vertices = scenario.elevated_graph.get_vertices() + scenario.maze_graph.get_vertices()
        xs = [vertex.x for vertex in vertices]
        ys = [vertex.y for vertex in vertices]
        self.center_x = (min(xs) + max(xs)) / 2
        self.center_y = (min(ys) + max(ys)) / 2
        self.scale = min((self.area.width - 110) / max(max(xs) - min(xs), 1),
                         (self.area.height - 110) / max(max(ys) - min(ys), 1))

        self.offsets = self.geometry.offsets(scenario.elevated_graph.get_edges(), self.to_screen)

    def point_to_screen(self, x, y):
        return (round(self.area.centerx + (x - self.center_x) * self.scale),
                round(self.area.centery - (y - self.center_y) * self.scale))

    def to_screen(self, vertex):
        return self.point_to_screen(vertex.x, vertex.y)

    def label(self, screen, text, point, color=(230, 240, 245)):
        rendered = self.label_font.render(text, True, color, (23, 40, 49))
        area = self.area.inflate(-8, -8)
        if rendered.get_width() > area.width:
            return
        rect = rendered.get_rect(topleft=point).clamp(area)
        # Labels for vertices and weights should not overlap when space is available.
        if point[1] < self.area.bottom - 42:
            for dy in (0, -16, 16, -32, 32, -48, 48, -64, 64):
                candidate = rendered.get_rect(topleft=(point[0], point[1] + dy)).clamp(area)
                if candidate.bottom < self.area.bottom - 39 and not any(candidate.colliderect(old) for old in self.labels):
                    rect = candidate
                    break
            else:
                return
            self.labels.append(rect)
        screen.blit(rendered, rect)

    def edge_point(self, edge, progress):
        return self.geometry.point(self.to_screen(edge.vertex_a), self.to_screen(edge.vertex_b),
                                   progress, self.offsets.get(edge, 0))

    def draw_edge(self, screen, edge, color, width=2, dashed=False):
        if not self.offsets.get(edge):
            points = [self.edge_point(edge, 0), self.edge_point(edge, 1)]
        else:
            points = [self.edge_point(edge, i / 24) for i in range(25)]
        if dashed:
            if len(points) == 2:
                self.dashed_line(screen, color, points[0], points[1], width)
            else:
                for i in range(0, len(points) - 1, 2):
                    pygame.draw.line(screen, color, points[i], points[i + 1], width)
        else:
            pygame.draw.lines(screen, color, False, points, width)

    def draw_edges(self, screen, edges, color, width=2):
        for edge in edges:
            self.draw_edge(screen, edge, color, width)

    def draw_weights(self, screen, scenario):
        for edge in scenario.elevated_graph.get_edges():
            x, y = self.edge_point(edge, .5)
            walk = f'{edge.walking_time:g}' if edge.walking_time is not None else '-'
            moto = f'{edge.motorcycle_time:g}' if edge.motorcycle_time is not None else '-'
            self.label(screen, f'{edge.id} {walk}/{moto}s', (x + 3, y - 17), (240, 211, 150))
        for edge in scenario.maze_graph.get_edges():
            x, y = self.edge_point(edge, .5)
            self.label(screen, f'{edge.id} {edge.get_travel_time():g}s', (x + 3, y - 17), (150, 210, 240))

    def dashed_line(self, screen, color, start, end, width=3):
        dx, dy = end[0] - start[0], end[1] - start[1]
        distance = (dx * dx + dy * dy) ** 0.5
        if distance == 0:
            return
        for step in range(0, int(distance) + 1, 14):
            a = step / distance
            b = min(step + 8, distance) / distance
            pygame.draw.line(screen, color, (start[0] + dx * a, start[1] + dy * a),
                             (start[0] + dx * b, start[1] + dy * b), width)

    def draw(self, screen, scenario, combat=None, selected_id=None, origin=None, destination=None):
        self.labels = []
        self.full_ranges = []
        previous = screen.get_clip()
        screen.set_clip(self.area.clip(previous))
        pygame.draw.rect(screen, (23, 40, 49), self.area)
        plan = scenario.defense_plan
        self.draw_edges(screen, scenario.maze_graph.get_edges(), (55, 120, 145))
        if self.show_coverage:
            covered = plan.get_covered_corridors()
            if selected_id in scenario.towers:
                covered = plan.corridors_by_tower.get(selected_id, set())
            for corridor_id in sorted(covered):
                self.draw_edges(screen, [scenario.maze_graph.get_edge(corridor_id)], (95, 175, 195), 8)
            for tower in scenario.towers.values():
                if selected_id in scenario.towers and tower.id != selected_id:
                    continue
                self.draw_radius(screen, tower.position, tower.position.surveillance_radius, (95, 175, 195), f"{tower.id} RV")
        if self.show_ranges and combat is not None:
            for tower, soldier in combat.active_defenders(scenario):
                if selected_id is None or selected_id == tower.id:
                    self.draw_radius(screen, tower.position, combat.effective_range(scenario, soldier, tower), self.range_colors[soldier.soldier_type], f"{tower.id} {soldier.soldier_type.value}")
        convoy = scenario.convoy
        if self.show_routes and convoy.route is not None and not convoy.is_eliminated():
            self.draw_edges(screen, convoy.route.edges, (255, 165, 90), 4)
        enabled = [edge for edge in scenario.elevated_graph.get_edges() if edge.enabled]
        self.draw_edges(screen, enabled, (155, 125, 65))
        if self.show_mst:
            # The original MST is retained, but closed edges never look open.
            self.draw_edges(screen, [edge for edge in plan.mst_edges if edge.enabled], (95, 225, 145), 4)
        self.draw_bridges(screen, scenario)
        if self.show_routes:
            for transfer in scenario.get_active_transfers():
                if transfer.current_segment is not None:
                    edge = transfer.current_segment.edge
                    self.draw_edge(screen, edge, (180, 145, 255), 3 if edge.enabled else 1, not edge.enabled)
                if transfer.route:
                    self.draw_edges(screen, [edge for edge in transfer.route.edges[transfer.next_edge_index:] if edge.enabled], (180, 145, 255), 3)
        for vertex in scenario.maze_graph.get_vertices():
            x, y = self.to_screen(vertex)
            name = f'Entry {vertex.id}' if vertex.is_entry() else f'Exit {vertex.id}' if vertex.is_exit() else vertex.id
            pygame.draw.circle(screen, (255, 145, 145) if vertex.is_exit() else (100, 190, 220), (x, y), 7)
            self.label(screen, name, (x + 8, y - 20))
        for vertex in scenario.elevated_graph.get_vertices():
            x, y = self.to_screen(vertex)
            tower = scenario.get_tower(vertex.id)
            if vertex.is_base():
                pygame.draw.polygon(screen, (235, 240, 245), [(x, y - 8), (x - 8, y + 6), (x + 8, y + 6)])
                name = f'Base {vertex.id}: {len(scenario.get_soldiers_at(vertex.id))}'
            elif tower is not None:
                pygame.draw.rect(screen, (245, 155, 65), (x - 7, y - 7, 14, 14))
                name = f'{vertex.id} {tower.occupant_count()}+{tower.reservation_count()}/3'
            else:
                color = (160, 220, 230) if vertex.is_heliport() else (235, 195, 100) if vertex.is_candidate() else (180, 180, 180)
                pygame.draw.rect(screen, color, (x - 5, y - 5, 10, 10))
                name = f'{vertex.id} ({vertex.position_type.value})'
                count = len(scenario.get_soldiers_at(vertex.id))
                if count:
                    name += f' [{count}]'
            if vertex.id == selected_id:
                pygame.draw.circle(screen, (255, 255, 255), (x, y), 15, 1)
            if vertex.id == origin:
                pygame.draw.circle(screen, (110, 245, 160), (x, y), 19, 2)
            if vertex.id == destination:
                pygame.draw.circle(screen, (250, 190, 90), (x, y), 23, 2)
            self.label(screen, name, (x + 8, y + 8))
        if self.show_labels:
            self.draw_weights(screen, scenario)
        self.draw_transfers(screen, scenario)
        self.draw_flights(screen, scenario)
        self.draw_convoy(screen, scenario)
        if self.full_ranges:
            names = list(dict.fromkeys(self.full_ranges))
            self.label(screen, f'Full-map ranges: {len(names)} | See Details for exact values', (self.area.x + 10, self.area.y + 28), (170, 240, 195))
        self.label(screen, 'Green: MST | Blue: maze/RV | Orange: convoy | Purple: ground | Cyan: flights', (self.area.x + 10, self.area.bottom - 37))
        self.label(screen, 'Road labels: walk/moto seconds | Maze: real seconds | Rings: green/blue/pink by unit', (self.area.x + 10, self.area.bottom - 19))
        screen.set_clip(previous)

    def draw_radius(self, screen, position, radius, color, name='Range'):
        if radius <= 0:
            return
        center = self.to_screen(position)
        pixels = radius * self.scale
        corners = (self.area.topleft, self.area.topright, self.area.bottomleft, self.area.bottomright)
        farthest = max(hypot(x - center[0], y - center[1]) for x, y in corners)
        if pixels >= farthest:
            # A huge circle covers the entire viewport; its boundary is off-screen.
            pygame.draw.rect(screen, color, self.area.inflate(-6, -6), 1)
            self.full_ranges.append(f'{name} ({radius:g}m)')
        elif pixels >= 1:
            pygame.draw.circle(screen, color, center, round(pixels), 1)

    def draw_convoy(self, screen, scenario):
        if scenario.convoy.is_eliminated():
            return
        x, y = self.point_to_screen(*scenario.convoy.get_position(scenario.clock.current_time))
        pygame.draw.circle(screen, (255, 115, 90), (x, y), 11, 3)
        self.label(screen, f'Enemies: {scenario.convoy.alive_count()}', (x + 14, y + 6), (255, 190, 175))

    def draw_transfers(self, screen, scenario):
        now = scenario.clock.current_time
        hovered = []
        for transfer in scenario.get_active_transfers():
            segment = transfer.current_segment
            if segment is not None:
                progress = segment.get_progress(now)
                if segment.origin is segment.edge.vertex_b:
                    progress = 1 - progress
                x, y = self.edge_point(segment.edge, progress)
            else:
                x, y = self.point_to_screen(*transfer.get_position(now))
            if transfer.is_stopped():
                pygame.draw.rect(screen, (240, 100, 100), (x - 7, y - 7, 14, 14), 2)
            elif transfer.medium is GroundMedium.MOTORCYCLE:
                pygame.draw.rect(screen, (255, 195, 90), (x - 8, y - 4, 16, 8))
            else:
                pygame.draw.circle(screen, (180, 145, 255), (x, y), 6)
            if pygame.Rect(x - 12, y - 12, 24, 24).collidepoint(pygame.mouse.get_pos()):
                hovered.append(f'{transfer.id}: {transfer.medium.value} x{transfer.get_soldier_count()} | {segment.edge.id if segment else transfer.state.value}')
        for index, text in enumerate(hovered):
            self.label(screen, text, (self.area.x + 10, self.area.y + 8 + index * 20))

    def draw_flights(self, screen, scenario):
        now = scenario.clock.current_time
        for helicopter in scenario.helicopters.values():
            if helicopter.position is not None:
                x, y = self.to_screen(helicopter.position)
                self.helicopter_marker(screen, x - 14, y - 12, helicopter.id)
        for flight in scenario.get_active_flights():
            if self.show_routes and flight.current_segment:
                segment = flight.current_segment
                self.dashed_line(screen, (95, 220, 220), self.to_screen(segment.origin), self.to_screen(segment.destination), 2)
            x, y = self.point_to_screen(*flight.get_position(now))
            self.helicopter_marker(screen, x, y, f'{flight.helicopter.id}: {flight.passenger_count()}/4')

    def helicopter_marker(self, screen, x, y, text):
        color = (95, 220, 220)
        pygame.draw.ellipse(screen, color, (x - 10, y - 5, 20, 10))
        pygame.draw.line(screen, color, (x - 15, y - 10), (x + 15, y - 10), 2)
        pygame.draw.line(screen, color, (x, y - 10), (x, y - 4), 2)
        self.label(screen, text, (x + 11, y - 20), color)

    def get_position_at(self, scenario, mouse_position):
        if not self.area.collidepoint(mouse_position):
            return None
        best, best_distance = None, 18 ** 2
        for vertex in scenario.elevated_graph.get_vertices():
            x, y = self.to_screen(vertex)
            distance = (x - mouse_position[0]) ** 2 + (y - mouse_position[1]) ** 2
            if distance < best_distance:
                best, best_distance = vertex, distance
        return best

    def get_tower_at(self, scenario, mouse_position):
        vertex = self.get_position_at(scenario, mouse_position)
        return scenario.get_tower(vertex.id) if vertex is not None else None

    def draw_bridges(self, screen, scenario):
        for edge in scenario.elevated_graph.get_edges():
            start, end = self.to_screen(edge.vertex_a), self.to_screen(edge.vertex_b)
            if not isinstance(edge, Bridge):
                if not edge.enabled:
                    self.draw_edge(screen, edge, (125, 125, 125), 3, True)
                continue
            color = (95, 225, 145) if edge.current_resistance == edge.max_resistance else (235, 180, 75)
            status = ''
            if not edge.enabled:
                color = (240, 105, 105)
                status = ' closed'
                for repair in scenario.reconstructions.values():
                    if repair.bridge is edge and repair.state.value != 'finished':
                        remaining = repair.get_remaining_time(scenario.clock.current_time)
                        if remaining is None:
                            status = ' waiting'
                        else:
                            color = (100, 165, 255)
                            status = f' repair {remaining:.1f}s'
                self.draw_edge(screen, edge, color, 4, True)
            else:
                # Keep the MST visible while indicating resistance at the midpoint.
                self.draw_edge(screen, edge, color, 2)
            x, y = self.edge_point(edge, .5)
            pygame.draw.circle(screen, color, (x, y), 5)
            self.label(screen, f'{edge.id}: {edge.current_resistance}/{edge.max_resistance}{status}', (x + 5, y + 5), color)
