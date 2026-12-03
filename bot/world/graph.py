"""地图连通图：跨图导航（Dijkstra）。边来自 wz_data.map_edges（传送门关系）。

阶段 2 接入真实 WZ 数据；本模块只负责通用图算法，不依赖游戏数据。
"""
from __future__ import annotations

import heapq
from dataclasses import dataclass


@dataclass(frozen=True)
class Edge:
    from_map: int
    to_map: int
    portal: str = ""
    cost: float = 1.0


class MapGraph:
    def __init__(self, edges=None):
        self._adj: dict[int, list[Edge]] = {}
        for e in edges or []:
            self.add(e)

    def add(self, edge: Edge) -> None:
        self._adj.setdefault(edge.from_map, []).append(edge)
        self._adj.setdefault(edge.to_map, [])  # 保证节点存在（孤岛也可见）

    def route(self, start: int, goal: int) -> tuple[float, list[int]]:
        """Dijkstra 最短路径。

        返回 (总代价, [地图 id 序列])；不可达返回 (inf, [])。
        """
        if start == goal:
            return (0.0, [start])
        dist = {start: 0.0}
        prev: dict[int, tuple[int, Edge]] = {}
        pq = [(0.0, start)]
        while pq:
            d, u = heapq.heappop(pq)
            if d > dist.get(u, float("inf")):
                continue
            if u == goal:
                break
            for e in self._adj.get(u, []):
                nd = d + e.cost
                if nd < dist.get(e.to_map, float("inf")):
                    dist[e.to_map] = nd
                    prev[e.to_map] = (u, e)
                    heapq.heappush(pq, (nd, e.to_map))
        if goal not in dist:
            return (float("inf"), [])
        path = [goal]
        while path[-1] != start:
            u, _ = prev[path[-1]]
            path.append(u)
        return (dist[goal], list(reversed(path)))

    def route_with_portals(self, start: int, goal: int):
        """返回 (总代价, [(当前图, 使用的传送门, 目标图), ...])，供执行层逐步走图。"""
        cost, path = self.route(start, goal)
        steps = []
        for i in range(len(path) - 1):
            u, v = path[i], path[i + 1]
            candidates = [e for e in self._adj.get(u, []) if e.to_map == v]
            edge = min(candidates, key=lambda e: e.cost)
            steps.append((u, edge.portal, v))
        return cost, steps
