from math import hypot

from Business.algorithms.depth_first_search import DepthFirstSearch
from Business.algorithms.prim import Prim
from Modelos.enums.ground_medium import GroundMedium
from Modelos.graph.elevated_connection import ElevatedConnection
from Modelos.graph.edge import Edge
from Modelos.planning.defense_plan import DefensePlan
from Modelos.scenario.scenario import Scenario


class TowerPlanningService:
    def __init__(self, prim: Prim, dfs: DepthFirstSearch):
        self.prim = prim
        self.dfs = dfs

    @staticmethod
    def walking_cost(edge: Edge) -> float | None:
        if isinstance(edge, ElevatedConnection) and edge.can_traverse(GroundMedium.WALK):
            return edge.get_time(GroundMedium.WALK)
        return None

    def create_plan(self, scenario: Scenario) -> DefensePlan:
        graph = scenario.elevated_graph
        mst = self.prim.execute(graph, scenario.base, self.walking_cost)
        distances = self.dfs.tree_distances(scenario.base, mst, self.walking_cost)

        candidates = [position for position in graph.vertices.values()
                      if position.is_candidate() and position.id in distances]
        corridors = scenario.maze_graph.edges
        coverage = {}

        # Cache geometric coverage; only the uncovered subset changes.
        for position in candidates:
            coverage[position.id] = set()
            for corridor in corridors.values():
                x, y = corridor.get_midpoint()
                if hypot(x - position.x, y - position.y) <= position.surveillance_radius:
                    coverage[position.id].add(corridor.id)

        selected = []
        covered = set()
        corridors_by_tower = {}
        scores = {}
        config = scenario.configuration
        rounds = []

        while candidates and len(selected) < config.max_towers:
            best = None
            best_key = None
            best_score = 0.0
            evaluations = []

            for position in candidates:
                uncovered = coverage[position.id] - covered
                length = sum(corridors[id].length for id in sorted(uncovered))
                distance = distances[position.id]
                score = length / (1 + distance / config.reference_time)
                evaluations.append({
                    'id': position.id, 'new_corridors': sorted(uncovered),
                    'new_length': length, 'distance': distance, 'score': score,
                })
                if score <= 0:
                    continue
                key = (-score, distance, position.id)
                if best_key is None or key < best_key:
                    best = position
                    best_key = key
                    best_score = score

            rounds.append({'evaluations': evaluations,
                           'selected': best.id if best is not None else None})
            if best is None:
                break

            selected.append(best)
            candidates.remove(best)
            covered.update(coverage[best.id])
            corridors_by_tower[best.id] = coverage[best.id].copy()
            scores[best.id] = best_score

        if len(selected) == config.max_towers:
            reason = 'Maximum tower count reached'
        elif not candidates:
            reason = 'No accessible candidates remain'
        else:
            reason = 'No candidate adds new coverage'
        return DefensePlan(mst, distances, selected, corridors_by_tower, scores, rounds, reason)
