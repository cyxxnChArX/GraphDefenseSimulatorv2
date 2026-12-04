from Modelos.enums.event_type import EventType
from Modelos.enums.reconstruction_state import ReconstructionState
from Modelos.enums.soldier_state import SoldierState
from Modelos.graph.bridge import Bridge
from Modelos.resources.reconstruction import Reconstruction
from Modelos.scenario.scenario import Scenario


class BridgeService:
    def complete_crossing(self, scenario: Scenario, bridge: Bridge) -> None:
        if not bridge.wear():
            return
        scenario.register_message(f'Bridge {bridge.id} destroyed')
        repair = Reconstruction(scenario.new_id('R'), bridge)
        scenario.register_reconstruction(repair)
        self.try_start_pending(scenario)

    def try_start_pending(self, scenario: Scenario) -> None:
        # Workers are available soldiers at the base; no extra trip is simulated.
        for repair in scenario.get_pending_reconstructions():
            available = sorted(
                (s for s in scenario.get_soldiers_at(scenario.base.id)
                 if s.state is SoldierState.AVAILABLE),
                key=lambda soldier: soldier.id,
            )
            count = repair.bridge.required_workers
            if len(available) < count:
                continue
            workers = available[:count]
            repair.assign_workers(workers)
            repair.start(scenario.clock.current_time)
            for soldier in workers:
                soldier.change_state(SoldierState.REBUILDING)
            scenario.event_agenda.schedule(repair.end_time, EventType.RECONSTRUCTION_END, repair.id)
            scenario.register_message(f'Reconstruction of {repair.bridge.id} started')

    def finish(self, scenario: Scenario, repair_id: str) -> bool:
        repair = scenario.get_reconstruction(repair_id)
        now = scenario.clock.current_time
        if repair is None or repair.state is not ReconstructionState.IN_PROGRESS or not repair.is_finished(now):
            return False
        repair.mark_finished(now)
        repair.bridge.restore()
        for soldier in repair.release_workers():
            soldier.change_state(SoldierState.AVAILABLE)
        scenario.register_message(f'Bridge {repair.bridge.id} restored')
        self.try_start_pending(scenario)
        return True
