from Business.services.air_transport_service import AirTransportService
from Business.services.soldier_service import SoldierService
from Business.services.combat_service import CombatService
from Business.services.convoy_service import ConvoyService
from Business.services.ground_transport_service import GroundTransportService
from Business.services.bridge_service import BridgeService
from Modelos.common.validation import finite_number
from Modelos.enums.event_type import EventType
from Modelos.enums.game_result import GameResult
from Modelos.enums.game_state import GameState
from Modelos.scenario.scenario import Scenario


class SimulationEngine:
    def __init__(self, soldiers: SoldierService, combat: CombatService, convoy: ConvoyService,
                 ground: GroundTransportService, bridges: BridgeService,
                 air: AirTransportService | None = None):
        self.soldiers = soldiers
        self.combat = combat
        self.convoy = convoy
        self.ground = ground
        self.bridges = bridges
        # Preserve compatibility with existing callers, including GameWindow.
        self.air = air if air is not None else AirTransportService(combat)

    def start(self, scenario: Scenario) -> None:
        if scenario.state is not GameState.PLANNED:
            raise ValueError('The scenario must be planned first')
        scenario.state = GameState.RUNNING
        scenario.register_message('Game started')
        if self.check_result(scenario):
            return
        scenario.event_agenda.schedule(scenario.clock.time_limit, EventType.TIME_LIMIT)
        self.convoy.start_next_segment(scenario)

    def buy_soldier(self, scenario, soldier_type):
        soldier = self.soldiers.buy(scenario, soldier_type)
        self.bridges.try_start_pending(scenario)
        return soldier

    def request_ground_transfer(self, scenario, soldier_ids, origin_id, destination_id, medium):
        return self.ground.request(scenario, soldier_ids, origin_id, destination_id, medium)

    def request_air_transfer(self, scenario, helicopter_id, soldier_ids, origin_id, destination_id):
        return self.air.request(scenario, helicopter_id, soldier_ids, origin_id, destination_id)

    def advance(self, scenario: Scenario, delta_time: float) -> None:
        delta_time = finite_number(delta_time, 'delta time', 0)
        if scenario.state is not GameState.RUNNING:
            return
        target = min(scenario.clock.current_time + delta_time, scenario.clock.time_limit)
        while scenario.state is GameState.RUNNING:
            event = scenario.event_agenda.peek_next()
            if event is None or event.instant > target:
                break
            scenario.clock.advance_to(event.instant)
            event = scenario.event_agenda.pop_next()
            self.process_event(scenario, event)
            if self.check_result(scenario, check_time=event.event_type is EventType.TIME_LIMIT):
                return
        if scenario.state is GameState.RUNNING:
            scenario.clock.advance_to(target)
            self.check_result(scenario)

    def process_event(self, scenario, event) -> None:
        kind = event.event_type
        if kind is EventType.SOLDIER_ATTACK:
            self.combat.attack(scenario, event.reference_id)
        elif kind is EventType.CONVOY_SEGMENT_END:
            self.convoy.finish_segment(scenario)
            if scenario.clock.current_time < scenario.clock.time_limit:
                self.convoy.start_next_segment(scenario)
        elif kind is EventType.GROUND_SEGMENT_END:
            self.ground.finish_segment(scenario, event.reference_id)
        elif kind is EventType.FLIGHT_SEGMENT_END:
            self.air.finish_segment(scenario, event.reference_id)
            self.bridges.try_start_pending(scenario)
        elif kind is EventType.RECONSTRUCTION_END:
            if self.bridges.finish(scenario, event.reference_id):
                self.ground.retry_stopped(scenario)
        elif kind is not EventType.TIME_LIMIT:
            raise ValueError(f'Unsupported event: {kind.value}')

    def check_result(self, scenario: Scenario, check_time: bool = True) -> bool:
        result = None
        if scenario.convoy.is_eliminated():
            result = GameResult.VICTORY_ELIMINATION
        elif not scenario.convoy.is_moving() and scenario.convoy.current_vertex is scenario.exit:
            result = GameResult.DEFEAT
        elif check_time and scenario.clock.reached_limit():
            result = GameResult.VICTORY_SURVIVAL
        if result is None:
            return False
        scenario.finish(result)
        scenario.register_message(f'Game finished: {result.value}')
        return True
