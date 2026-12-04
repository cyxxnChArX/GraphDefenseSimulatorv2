import json
from pathlib import Path

from Business.ports.scenario_repository import ScenarioRepository
from Modelos.enums.elevated_position_type import ElevatedPositionType
from Modelos.enums.enemy_type import EnemyType
from Modelos.enums.graph_type import GraphType
from Modelos.enums.maze_position_type import MazePositionType
from Modelos.graph.bridge import Bridge
from Modelos.graph.corridor import Corridor
from Modelos.graph.elevated_connection import ElevatedConnection
from Modelos.graph.elevated_position import ElevatedPosition
from Modelos.graph.graph import Graph
from Modelos.graph.maze_position import MazePosition
from Modelos.movement.convoy import Convoy
from Modelos.movement.helicopter import Helicopter
from Modelos.scenario.configuration import Configuration
from Modelos.scenario.scenario import Scenario
from Modelos.units.enemy_unit import EnemyUnit
from Modelos.common.validation import identifier, integer


class JsonScenarioRepository(ScenarioRepository):
    def load(self, source: str) -> Scenario:
        with Path(source).open(encoding='utf-8') as file:
            data = json.load(file)
        try:
            return self._build_scenario(data)
        except (KeyError, TypeError, AttributeError, OverflowError) as error:
            raise ValueError(f'Invalid scenario structure: {error}') from error

    def _build_scenario(self, data: dict) -> Scenario:
        if not isinstance(data, dict):
            raise ValueError('Scenario must be a JSON object')
        for name in ('elevated_graph', 'maze_graph'):
            graph_data = data[name]
            if not isinstance(graph_data, dict):
                raise ValueError(f'{name} must be an object')
            for key in ('vertices', 'edges'):
                if not isinstance(graph_data[key], list):
                    raise ValueError(f'{name}.{key} must be a list')
        if not isinstance(data['helicopters'], list):
            raise ValueError('Helicopters must be a list')
        if not isinstance(data['convoy'], dict) or not isinstance(data['configuration'], dict):
            raise ValueError('Convoy and configuration must be objects')

        elevated = self._build_elevated_graph(data['elevated_graph'])
        maze = self._build_maze_graph(data['maze_graph'])
        entry = next((v for v in maze.vertices.values() if v.is_entry()), None)
        if entry is None:
            raise ValueError('Missing maze entry')

        config = data['configuration']
        configuration = Configuration(
            config['max_towers'], config['reference_time'], config['alpha'], config['beta'],
        )
        convoy = self._build_convoy(entry, data['convoy'])
        scenario = Scenario(identifier(data['name']), elevated, maze, configuration,
                            convoy, data['initial_budget'])

        for item in data['helicopters']:
            position = self._find_vertex(elevated, item['position'])
            helicopter = Helicopter(item['id'], item['speed'], item['cost'],
                                    item['max_uses'], position)
            scenario.register_helicopter(helicopter)

        return scenario

    @staticmethod
    def _find_vertex(graph: Graph, vertex_id: str):
        vertex = graph.get_vertex(vertex_id)
        if vertex is None:
            raise ValueError(f'Unknown vertex: {vertex_id}')
        return vertex

    def _build_elevated_graph(self, data: dict) -> Graph:
        graph = Graph(GraphType.ELEVATED)
        for item in data['vertices']:
            vertex = ElevatedPosition(
                item['id'], item['x'], item['y'], ElevatedPositionType(item['type']),
                item.get('surveillance_radius'), item.get('height'),
            )
            graph.add_vertex(vertex)

        for item in data['edges']:
            a = self._find_vertex(graph, item['vertex_a'])
            b = self._find_vertex(graph, item['vertex_b'])
            common = dict(id=item['id'], vertex_a=a, vertex_b=b,
                          walking_time=item['walking_time'],
                          motorcycle_time=item['motorcycle_time'],
                          enabled=item.get('enabled', True))
            if item['type'] == 'road':
                edge = ElevatedConnection(**common)
            elif item['type'] == 'bridge':
                edge = Bridge(**common, max_resistance=item['max_resistance'],
                              current_resistance=item.get('current_resistance'),
                              reconstruction_time=item['reconstruction_time'],
                              required_workers=item['required_workers'])
            else:
                raise ValueError(f"Unknown elevated edge type: {item['type']}")
            graph.add_edge(edge)

        return graph

    def _build_maze_graph(self, data: dict) -> Graph:
        graph = Graph(GraphType.MAZE)
        for item in data['vertices']:
            graph.add_vertex(MazePosition(item['id'], item['x'], item['y'],
                                         MazePositionType(item['type'])))

        for item in data['edges']:
            if item.get('enabled', True) is not True:
                raise ValueError('Maze corridors must initially be enabled')
            a = self._find_vertex(graph, item['vertex_a'])
            b = self._find_vertex(graph, item['vertex_b'])
            graph.add_edge(Corridor(item['id'], a, b, item['length'], item['speed']))

        return graph

    @staticmethod
    def _build_convoy(entry: MazePosition, data: dict) -> Convoy:
        units = []
        if set(data) != {enemy_type.value for enemy_type in EnemyType}:
            raise ValueError('Convoy must define tank, truck and robot quantities')
        for enemy_type in EnemyType:
            count = integer(data[enemy_type.value], enemy_type.value)
            for index in range(1, count + 1):
                units.append(EnemyUnit(f'{enemy_type.value}-{index:03d}', enemy_type))
        if not units:
            raise ValueError('The initial convoy must contain at least one unit')
        return Convoy(entry, units)
