from __future__ import annotations

from Modelos.graph.corridor import Corridor
from Modelos.graph.elevated_connection import ElevatedConnection
from Modelos.graph.elevated_position import ElevatedPosition
from Modelos.graph.graph import Graph


class DefensePlan:
    def __init__(
        self,
        mst_edges: list[ElevatedConnection],
        distances_from_base: dict[str, float],
        selected_positions: list[ElevatedPosition],
        corridors_by_tower: dict[str, set[str]],
        selection_scores: dict[str, float],
        selection_rounds=None,
        stop_reason: str = "",
    ):
        self.mst_edges = mst_edges.copy()
        self.distances_from_base = distances_from_base.copy()
        self.selected_positions = selected_positions.copy()
        self.corridors_by_tower = {id: ids.copy() for id, ids in corridors_by_tower.items()}
        self.selection_scores = selection_scores.copy()
        self.selection_rounds = selection_rounds if selection_rounds is not None else []
        self.stop_reason = stop_reason

    def get_mst_total_weight(self) -> float:
        return sum(edge.walking_time for edge in self.mst_edges)

    def get_distance(self, position_id: str) -> float | None:
        return self.distances_from_base.get(position_id)

    def get_covered_corridors(self) -> set[str]:
        return set().union(*self.corridors_by_tower.values())

    def get_total_coverage(self, maze_graph: Graph) -> float:
        covered = self.get_covered_corridors()
        return sum(
            edge.length for edge_id, edge in maze_graph.edges.items()
            if edge_id in covered and isinstance(edge, Corridor)
        )

    def get_tower_count(self) -> int:
        return len(self.selected_positions)
