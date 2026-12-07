from Business.algorithms.dijkstra import Dijkstra
from Business.services.bridge_service import BridgeService
from Business.services.combat_service import CombatService
from Modelos.enums.event_type import EventType
from Modelos.enums.game_state import GameState
from Modelos.enums.ground_medium import GroundMedium
from Modelos.enums.soldier_state import SoldierState
from Modelos.enums.transfer_state import TransferState
from Modelos.graph.bridge import Bridge
from Modelos.graph.elevated_connection import ElevatedConnection
from Modelos.movement.ground_transfer import GroundTransfer
from Modelos.movement.movement_segment import MovementSegment
from Modelos.scenario.scenario import Scenario


class GroundTransportService:
    def __init__(self, dijkstra: Dijkstra, combat: CombatService, bridges: BridgeService):
        self.dijkstra = dijkstra
        self.combat = combat
        self.bridges = bridges

    def find_route(self, scenario, origin, destination, medium):
        def weight(edge):
            if isinstance(edge, ElevatedConnection) and edge.can_traverse(medium):
                return edge.get_time(medium)
            return None
        return self.dijkstra.execute(scenario.elevated_graph, origin, destination, weight)

    def request(self, scenario: Scenario, soldier_ids: list[str], origin_id: str,
                destination_id: str, medium: GroundMedium) -> GroundTransfer:
        if scenario.state is not GameState.RUNNING:
            raise ValueError('The game is not running')
        medium = GroundMedium(medium)
        limit = 1 if medium is GroundMedium.WALK else 2
        if not 1 <= len(soldier_ids) <= limit or len(set(soldier_ids)) != len(soldier_ids):
            raise ValueError('Invalid passenger count')
        origin = scenario.elevated_graph.get_vertex(origin_id)
        destination = scenario.elevated_graph.get_vertex(destination_id)
        if origin is None or destination is None or origin is destination:
            raise ValueError('Invalid transfer endpoints')
        soldiers = []
        for soldier_id in soldier_ids:
            soldier = scenario.get_soldier(soldier_id)
            if soldier is None or not soldier.is_available() or soldier.position is not origin:
                raise ValueError('Soldier is unavailable at the origin')
            soldiers.append(soldier)
        tower = scenario.get_tower(destination.id)
        if tower is not None and not tower.has_space(len(soldiers)):
            raise ValueError('Destination tower has insufficient capacity')
        route = self.find_route(scenario, origin, destination, medium)
        if route is None:
            raise ValueError('No valid ground route')

        transfer = GroundTransfer(scenario.new_id('T'), medium, soldiers, origin, destination, route)
        if tower is not None and not tower.reserve_spaces(soldiers, transfer.id):
            raise ValueError('Cannot reserve destination tower')
        scenario.register_transfer(transfer)
        source_tower = scenario.get_tower(origin.id)
        for soldier in soldiers:
            if source_tower is not None:
                source_tower.remove_soldier(soldier.id)
            self.combat.deactivate(scenario, soldier)
            soldier.change_state(SoldierState.IN_TRANSIT)
        scenario.register_message(f'Transfer {transfer.id}: {origin.id} -> {destination.id}')
        self.start_next_segment(scenario, transfer)
        return transfer

    def start_next_segment(self, scenario: Scenario, transfer: GroundTransfer) -> None:
        if transfer.current_segment is not None:
            return
        if transfer.is_at_destination():
            self.arrive(scenario, transfer)
            return
        # Replan if any remaining edge is no longer usable.
        remaining = [] if transfer.route is None else transfer.route.edges[transfer.next_edge_index:]
        if not remaining or any(not edge.can_traverse(transfer.medium) for edge in remaining):
            route = self.find_route(scenario, transfer.current_vertex, transfer.destination, transfer.medium)
            if route is None:
                if not transfer.is_stopped():
                    transfer.mark_stopped()
                    scenario.register_message(f'Transfer {transfer.id} stopped: no route')
                for soldier in transfer.soldiers:
                    soldier.change_position(transfer.current_vertex)
                    soldier.change_state(SoldierState.STOPPED)
                return
            transfer.assign_route(route)
            scenario.register_message(f'Transfer {transfer.id} recalculated: ' + ' -> '.join(v.id for v in route.get_vertices()) + ' | edges ' + ', '.join(e.id for e in route.edges))
        edge = transfer.get_next_edge()
        now = scenario.clock.current_time
        segment = MovementSegment(transfer.current_vertex, edge.get_neighbor(transfer.current_vertex),
                                  edge, now, now + edge.get_time(transfer.medium))
        transfer.start_segment(segment)
        scenario.register_message(f'Transfer {transfer.id} entered {edge.id}: {segment.origin.id} -> {segment.destination.id}')
        for soldier in transfer.soldiers:
            soldier.change_position(None)
            soldier.change_state(SoldierState.IN_TRANSIT)
        scenario.event_agenda.schedule(segment.end_time, EventType.GROUND_SEGMENT_END, transfer.id)

    def finish_segment(self, scenario: Scenario, transfer_id: str) -> None:
        transfer = scenario.get_transfer(transfer_id)
        if transfer is None or transfer.current_segment is None:
            return
        if not transfer.current_segment.is_finished(scenario.clock.current_time):
            return
        edge = transfer.current_segment.edge
        transfer.finish_segment()
        scenario.register_message(f'Transfer {transfer.id} completed {edge.id} at {transfer.current_vertex.id}')
        for soldier in transfer.soldiers:
            soldier.change_position(transfer.current_vertex)
        if isinstance(edge, Bridge) and transfer.medium is GroundMedium.MOTORCYCLE:
            self.bridges.complete_crossing(scenario, edge)
        self.start_next_segment(scenario, transfer)

    def arrive(self, scenario: Scenario, transfer: GroundTransfer) -> None:
        tower = scenario.get_tower(transfer.destination.id)
        for soldier in transfer.soldiers:
            soldier.change_position(transfer.destination)
            if tower is not None:
                if not tower.enter_soldier(soldier, transfer.id):
                    raise RuntimeError('Missing confirmed tower reservation')
                soldier.change_state(SoldierState.IN_TOWER)
                self.combat.activate(scenario, soldier)
            else:
                soldier.change_state(SoldierState.AVAILABLE)
        transfer.mark_finished()
        scenario.register_message(f'Transfer {transfer.id} arrived at {transfer.destination.id}')
        self.bridges.try_start_pending(scenario)

    def retry_stopped(self, scenario: Scenario) -> None:
        for transfer in scenario.get_stopped_transfers():
            self.start_next_segment(scenario, transfer)
