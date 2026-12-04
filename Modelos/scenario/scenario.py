from __future__ import annotations

from Modelos.resources.budget import Budget
from Modelos.events.clock import Clock
from Modelos.scenario.configuration import Configuration
from Modelos.movement.convoy import Convoy
from Modelos.planning.defense_plan import DefensePlan
from Modelos.graph.elevated_position import ElevatedPosition
from Modelos.events.event_agenda import EventAgenda
from Modelos.movement.flight import Flight
from Modelos.enums.flight_state import FlightState
from Modelos.enums.game_result import GameResult
from Modelos.enums.game_state import GameState
from Modelos.graph.graph import Graph
from Modelos.enums.graph_type import GraphType
from Modelos.movement.ground_transfer import GroundTransfer
from Modelos.movement.helicopter import Helicopter
from Modelos.resources.reconstruction import Reconstruction
from Modelos.enums.reconstruction_state import ReconstructionState
from Modelos.movement.route import Route
from Modelos.units.soldier import Soldier
from Modelos.units.tower import Tower
from Modelos.enums.transfer_state import TransferState


class Scenario:
    def __init__(
        self,
        name: str,
        elevated_graph: Graph,
        maze_graph: Graph,
        configuration: Configuration,
        convoy: Convoy,
        initial_budget: int,
    ):
        if (
            elevated_graph.graph_type is not GraphType.ELEVATED
            or maze_graph.graph_type is not GraphType.MAZE
        ):
            raise ValueError('Incorrect graph types')
        bases = [v for v in elevated_graph.vertices.values() if v.is_base()]
        entries = [v for v in maze_graph.vertices.values() if v.is_entry()]
        exits = [v for v in maze_graph.vertices.values() if v.is_exit()]
        if len(bases) != 1 or len(entries) != 1 or len(exits) != 1:
            raise ValueError('Scenario requires one base, one entry and one exit')
        if convoy.current_vertex is not entries[0] or convoy.is_moving():
            raise ValueError('Convoy must start at the maze entry')
        self.name = name
        self.elevated_graph = elevated_graph
        self.maze_graph = maze_graph
        self.base = bases[0]
        self.entry = entries[0]
        self.exit = exits[0]
        self.configuration = configuration
        self.convoy = convoy
        self.defense_plan: DefensePlan | None = None
        self.towers: dict[str, Tower] = {}
        self.soldiers: dict[str, Soldier] = {}
        self.helicopters: dict[str, Helicopter] = {}
        self.transfers: dict[str, GroundTransfer] = {}
        self.flights: dict[str, Flight] = {}
        self.reconstructions: dict[str, Reconstruction] = {}
        self.budget = Budget(initial_budget)
        self.clock = Clock()
        self.event_agenda = EventAgenda()
        self.initial_convoy_route: Route | None = None
        self.state = GameState.LOADED
        self.result: GameResult | None = None
        self.history: list[tuple[float, str]] = []
        self._id_counters: dict[str, int] = {}

    def get_tower(self, id: str) -> Tower | None:
        return self.towers.get(id)

    def get_soldier(self, id: str) -> Soldier | None:
        return self.soldiers.get(id)

    def get_helicopter(self, id: str) -> Helicopter | None:
        return self.helicopters.get(id)

    def get_transfer(self, id: str) -> GroundTransfer | None:
        return self.transfers.get(id)

    def get_flight(self, id: str) -> Flight | None:
        return self.flights.get(id)

    def get_reconstruction(self, id: str) -> Reconstruction | None:
        return self.reconstructions.get(id)

    def _register(self, collection: dict, entity) -> None:
        if entity.id in collection:
            raise ValueError(f'Duplicate identifier: {entity.id}')
        collection[entity.id] = entity

    def _require_position(self, position: ElevatedPosition) -> None:
        if position is None or self.elevated_graph.get_vertex(position.id) is not position:
            raise ValueError('Position does not belong to the elevated graph')

    def _require_soldiers(self, soldiers: list[Soldier]) -> None:
        if any(self.soldiers.get(s.id) is not s for s in soldiers):
            raise ValueError('All soldiers must belong to this scenario')

    def register_tower(self, tower: Tower) -> None:
        if (
            self.state not in (GameState.LOADED, GameState.PLANNED)
            or len(self.towers) >= self.configuration.max_towers
        ):
            raise ValueError('Tower installation is not allowed')
        self._require_position(tower.position)
        self._register(self.towers, tower)

    def register_soldier(self, soldier: Soldier) -> None:
        self._require_position(soldier.position)
        if soldier.position is not self.base:
            raise ValueError('New soldiers must appear at the base')
        self._register(self.soldiers, soldier)

    def register_helicopter(self, helicopter: Helicopter) -> None:
        self._require_position(helicopter.position)
        self._register(self.helicopters, helicopter)

    def register_transfer(self, transfer: GroundTransfer) -> None:
        self._require_position(transfer.origin)
        self._require_position(transfer.destination)
        self._require_soldiers(transfer.soldiers)
        self._register(self.transfers, transfer)

    def register_flight(self, flight: Flight) -> None:
        self._require_position(flight.origin)
        self._require_position(flight.requested_destination)
        self._require_soldiers(flight.requested_soldiers)
        if self.helicopters.get(flight.helicopter.id) is not flight.helicopter:
            raise ValueError('Helicopter does not belong to this scenario')
        self._register(self.flights, flight)

    def register_reconstruction(self, reconstruction: Reconstruction) -> None:
        if self.elevated_graph.get_edge(reconstruction.bridge.id) is not reconstruction.bridge:
            raise ValueError('Bridge does not belong to this scenario')
        if any(
            repair.bridge is reconstruction.bridge
            and repair.state is not ReconstructionState.FINISHED
            for repair in self.reconstructions.values()
        ):
            raise ValueError('Bridge already has an active or pending reconstruction')
        self._register(self.reconstructions, reconstruction)

    def get_soldiers_at(self, position_id: str) -> list[Soldier]:
        return [s for s in self.soldiers.values() if s.position is not None and s.position.id == position_id]

    def get_available_soldiers(self) -> list[Soldier]:
        return [s for s in self.soldiers.values() if s.is_available()]

    def get_active_transfers(self) -> list[GroundTransfer]:
        return [t for t in self.transfers.values() if t.state in (TransferState.IN_PROGRESS, TransferState.STOPPED)]

    def get_stopped_transfers(self) -> list[GroundTransfer]:
        return [t for t in self.transfers.values() if t.is_stopped()]

    def get_active_flights(self) -> list[Flight]:
        return [f for f in self.flights.values() if f.state is not FlightState.FINISHED]

    def get_pending_reconstructions(self) -> list[Reconstruction]:
        return [r for r in self.reconstructions.values() if r.state is ReconstructionState.PENDING]

    def register_message(self, message: str) -> None:
        self.history.append((self.clock.current_time, message))

    def new_id(self, prefix: str) -> str:
        # Use a distinct prefix for each entity collection.
        collections = (
            self.towers, self.soldiers, self.helicopters,
            self.transfers, self.flights, self.reconstructions,
        )
        while True:
            self._id_counters[prefix] = self._id_counters.get(prefix, 0) + 1
            id = f'{prefix}{self._id_counters[prefix]:04d}'
            if not any(id in collection for collection in collections):
                return id

    def finish(self, result: GameResult) -> None:
        if self.state is not GameState.RUNNING:
            raise ValueError('Only a running game can finish')
        self.result = GameResult(result)
        self.state = GameState.FINISHED
        self.event_agenda.clear()
