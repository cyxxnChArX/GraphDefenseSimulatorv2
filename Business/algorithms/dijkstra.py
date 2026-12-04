from math import inf, isfinite
from typing import Callable

from Modelos.graph.edge import Edge
from Modelos.graph.graph import Graph
from Modelos.graph.vertex import Vertex
from Modelos.movement.route import Route


class Dijkstra:
    def execute(
        self, graph: Graph, origin: Vertex, destination: Vertex,
        weight: Callable[[Edge], float | None],
        forbidden_first_neighbor: Vertex | None = None,
    ) -> Route | None:
        if (graph.get_vertex(origin.id) is not origin
                or graph.get_vertex(destination.id) is not destination):
            raise ValueError('Both endpoints must belong to the graph')

        distances = {vertex_id: inf for vertex_id in graph.vertices}
        paths = {origin.id: (origin.id,)}
        predecessors = {}
        visited = set()
        distances[origin.id] = 0.0

        while True:
            current = None
            best_key = None

            # Select the globally closest unvisited vertex.
            for vertex_id, distance in distances.items():
                if vertex_id in visited or distance == inf:
                    continue
                key = (distance, paths[vertex_id])
                if best_key is None or key < best_key:
                    best_key = key
                    current = graph.vertices[vertex_id]

            if current is None:
                return None
            if current is destination:
                break

            visited.add(current.id)
            for edge in current.adjacencies:
                if not edge.enabled:
                    continue
                neighbor = edge.get_neighbor(current)
                if neighbor.id in visited:
                    continue
                if current is origin and neighbor is forbidden_first_neighbor:
                    continue
                cost = weight(edge)
                if cost is None:
                    continue
                if not isfinite(cost) or cost <= 0:
                    raise ValueError('Dijkstra requires finite positive costs in this project')

                candidate = distances[current.id] + cost
                candidate_path = paths[current.id] + (neighbor.id,)
                old_distance = distances[neighbor.id]
                if not isfinite(candidate):
                    raise ValueError('Route cost is too large')
                if (candidate < old_distance or
                        (candidate == old_distance and candidate_path < paths[neighbor.id])):
                    distances[neighbor.id] = candidate
                    paths[neighbor.id] = candidate_path
                    predecessors[neighbor.id] = (current, edge)

        edges = []
        current = destination
        while current is not origin:
            previous, edge = predecessors[current.id]
            edges.append(edge)
            current = previous

        edges.reverse()
        return Route(origin, edges, distances[destination.id])
