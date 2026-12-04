from __future__ import annotations

from Modelos.graph.corridor import Corridor
from Modelos.graph.edge import Edge
from Modelos.graph.elevated_connection import ElevatedConnection
from Modelos.graph.elevated_position import ElevatedPosition
from Modelos.enums.graph_type import GraphType
from Modelos.graph.maze_position import MazePosition
from Modelos.graph.vertex import Vertex


class Graph:
    def __init__(self, graph_type: GraphType):
        self.graph_type = GraphType(graph_type)
        self.vertices: dict[str, Vertex] = {}
        self.edges: dict[str, Edge] = {}

    def add_vertex(self, vertex: Vertex) -> None:
        expected = ElevatedPosition if self.graph_type is GraphType.ELEVATED else MazePosition
        if not isinstance(vertex, expected) or vertex.id in self.vertices or vertex.adjacencies:
            raise ValueError('Invalid, already connected or duplicate vertex')
        self.vertices[vertex.id] = vertex

    def add_edge(self, edge: Edge) -> None:
        expected = ElevatedConnection if self.graph_type is GraphType.ELEVATED else Corridor
        if not isinstance(edge, expected) or edge.id in self.edges:
            raise ValueError('Invalid or duplicate edge')
        a, b = edge.get_endpoints()
        if self.vertices.get(a.id) is not a or self.vertices.get(b.id) is not b:
            raise ValueError('Both endpoints must belong to this graph')
        if any(existing.contains_vertex(b) for existing in a.adjacencies):
            raise ValueError('Parallel edges are not supported')
        if edge in a.adjacencies or edge in b.adjacencies:
            raise ValueError('Edge is already registered in an adjacency list')
        self.edges[edge.id] = edge
        a.add_adjacency(edge)
        b.add_adjacency(edge)

    def get_vertex(self, id: str) -> Vertex | None:
        return self.vertices.get(id)

    def get_edge(self, id: str) -> Edge | None:
        return self.edges.get(id)

    def has_vertex(self, id: str) -> bool:
        return id in self.vertices

    def has_edge(self, id: str) -> bool:
        return id in self.edges

    def get_vertices(self) -> list[Vertex]:
        return list(self.vertices.values())

    def get_edges(self) -> list[Edge]:
        return list(self.edges.values())

    def vertex_count(self) -> int:
        return len(self.vertices)

    def edge_count(self) -> int:
        return len(self.edges)
