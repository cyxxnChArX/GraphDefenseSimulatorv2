from math import hypot

from Business.services.combat_service import CombatService
from Modelos.enums.event_type import EventType
from Modelos.enums.flight_state import FlightState
from Modelos.enums.game_state import GameState
from Modelos.enums.soldier_state import SoldierState
from Modelos.movement.flight import Flight
from Modelos.movement.movement_segment import MovementSegment
from Modelos.scenario.scenario import Scenario


class AirTransportService:
    def __init__(self, combat: CombatService):
        self.combat = combat

    def distance(self, origin, destination) -> float:
        return hypot(destination.x - origin.x, destination.y - origin.y)

    def request(self, scenario: Scenario, helicopter_id: str,
                soldier_ids: list[str], origin_id: str,
                destination_id: str) -> Flight:
        if scenario.state is not GameState.RUNNING:
            raise ValueError('The game is not running')

        helicopter = scenario.get_helicopter(helicopter_id)
        if helicopter is None or not helicopter.is_available():
            raise ValueError('Helicopter is unavailable')
        if (not helicopter.can_transport(len(soldier_ids))
                or len(set(soldier_ids)) != len(soldier_ids)):
            raise ValueError('Invalid flight passenger count')

        origin = scenario.elevated_graph.get_vertex(origin_id)
        destination = scenario.elevated_graph.get_vertex(destination_id)
        if origin is None or destination is None or origin is destination:
            raise ValueError('Invalid flight endpoints')
        if not scenario.budget.can_pay(helicopter.cost):
            raise ValueError('Insufficient budget for flight')

        soldiers = []
        for soldier_id in soldier_ids:
            soldier = scenario.get_soldier(soldier_id)
            if soldier is None or not soldier.is_available() or soldier.position is not origin:
                raise ValueError('Soldier is unavailable at the pickup position')
            soldiers.append(soldier)

        # All user-request validations precede changes to the scenario.
        flight = Flight(scenario.new_id('F'), helicopter, soldiers, origin, destination)
        tower = scenario.get_tower(destination.id)
        if tower is not None:
            self.reserve_available_spaces(tower, soldiers, flight.id)

        scenario.register_flight(flight)
        scenario.budget.debit(helicopter.cost)
        helicopter.occupy()
        helicopter.register_use()
        for soldier in soldiers:
            soldier.change_state(SoldierState.RESERVED_FLIGHT)

        scenario.register_message(
            f'Flight {flight.id} authorized: {origin.id} -> {destination.id}; cost {helicopter.cost}'
        )
        if flight.current_position is origin:
            self.pickup(scenario, flight)
        else:
            self.start_segment(scenario, flight, origin)
        return flight

    def reserve_available_spaces(self, tower, soldiers, flight_id: str) -> None:
        # Reserve only the passengers that can fit at this stop.
        quantity = min(len(soldiers), tower.get_available_capacity())
        if quantity > 0 and not tower.reserve_spaces(soldiers[:quantity], flight_id):
            raise RuntimeError('Cannot reserve available tower spaces')

    def start_segment(self, scenario: Scenario, flight: Flight, destination) -> None:
        origin = flight.current_position
        now = scenario.clock.current_time
        duration = self.distance(origin, destination) / flight.helicopter.speed
        segment = MovementSegment(origin, destination, None, now, now + duration)
        flight.start_segment(segment)
        scenario.event_agenda.schedule(segment.end_time, EventType.FLIGHT_SEGMENT_END, flight.id)
        scenario.register_message(f'Flight {flight.id}: {origin.id} -> {destination.id}')

    def pickup(self, scenario: Scenario, flight: Flight) -> None:
        flight.board(flight.requested_soldiers)
        source_tower = scenario.get_tower(flight.origin.id)
        for soldier in flight.get_passengers():
            if source_tower is not None:
                source_tower.remove_soldier(soldier.id)
            self.combat.deactivate(scenario, soldier)
            soldier.change_position(None)
            soldier.change_state(SoldierState.IN_TRANSIT)
        scenario.register_message(f'Flight {flight.id} picked up {flight.passenger_count()} soldiers')
        self.start_segment(scenario, flight, flight.requested_destination)

    def finish_segment(self, scenario: Scenario, flight_id: str) -> None:
        flight = scenario.get_flight(flight_id)
        if flight is None or flight.current_segment is None:
            return
        if not flight.current_segment.is_finished(scenario.clock.current_time):
            return
        flight.finish_segment()
        if flight.state is FlightState.PICKUP:
            self.pickup(scenario, flight)
        else:
            self.arrive(scenario, flight)

    def arrive(self, scenario: Scenario, flight: Flight) -> None:
        tower = scenario.get_tower(flight.current_position.id)
        if tower is None:
            # At the base or another non-tower position, all passengers can leave.
            soldiers = flight.disembark(flight.passenger_count())
            for soldier in soldiers:
                soldier.change_position(flight.current_position)
                soldier.change_state(SoldierState.AVAILABLE)
        else:
            self.unload_at_tower(scenario, flight, tower)

        if not flight.has_passengers():
            self.finish(scenario, flight)
            return

        next_tower = self.find_nearest_tower(scenario, flight.current_position)
        if next_tower is None:
            flight.state = FlightState.RETURNING
            scenario.register_message(f'Flight {flight.id}: no free tower spaces; returning to base')
            self.start_segment(scenario, flight, scenario.base)
        else:
            flight.state = FlightState.DISTRIBUTING
            self.reserve_available_spaces(next_tower, flight.get_passengers(), flight.id)
            scenario.register_message(f'Flight {flight.id}: distributing surplus to {next_tower.id}')
            self.start_segment(scenario, flight, next_tower.position)

    def unload_at_tower(self, scenario: Scenario, flight: Flight, tower) -> None:
        passengers = flight.get_passengers()
        # The reserved passengers are always the first passengers in the list.
        # New spaces that became free during the trip can also be used.
        reserved = 0
        for soldier in passengers:
            if tower.reservations.get(soldier.id) == flight.id:
                reserved += 1
            else:
                break
        self.reserve_available_spaces(tower, passengers[reserved:], flight.id)
        quantity = 0
        for soldier in passengers:
            if tower.reservations.get(soldier.id) != flight.id:
                break
            quantity += 1

        for soldier in flight.disembark(quantity):
            if not tower.enter_soldier(soldier, flight.id):
                raise RuntimeError('Missing confirmed flight reservation')
            soldier.change_position(tower.position)
            soldier.change_state(SoldierState.IN_TOWER)
            self.combat.activate(scenario, soldier)
        scenario.register_message(f'Flight {flight.id} unloaded {quantity} soldiers at {tower.id}')

    def find_nearest_tower(self, scenario: Scenario, position):
        best_tower = None
        best_distance = None
        for tower in scenario.towers.values():
            if tower.position is position or not tower.has_space(1):
                continue
            distance = self.distance(position, tower.position)
            if (best_tower is None or distance < best_distance
                    or (distance == best_distance and tower.id < best_tower.id)):
                best_tower = tower
                best_distance = distance
        return best_tower

    def finish(self, scenario: Scenario, flight: Flight) -> None:
        flight.mark_finished()
        flight.helicopter.release(flight.current_position)
        scenario.register_message(f'Flight {flight.id} finished at {flight.current_position.id}')
