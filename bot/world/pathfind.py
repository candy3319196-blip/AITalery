"""单图寻路: foothold 可达图 + 跳跃物理判定 + A*

数据来源: wz_data/maple.sqlite 的 footholds 表(平台段 x1,y1,x2,y2,prev,next,layer)。
模型:
  - 节点 = 平台段(foothold); 段为水平段(可站)或垂直段(墙, 不可站, 只做行走链)
  - 行走边: prev/next 链(同层地面衔接)
  - 跳跃边: 用跳跃物理判定"从平台 A 能否跳到平台 B"(方向对称近似)
  - 攀爬边: 绳/梯连接(数据就绪后启用, 见 build 的 ropes/ladders 参数)

跳跃参数 JumpParams 为经验值, 游戏内实测标定后替换(见 docs/导航方案设计.md):
  walk_speed 0.125 px/ms, jump_vy0 0.55 px/ms, gravity 0.0007 px/ms^2
  (派生: 最大跳高 = vy0^2/2g ≈ 216px, 最远水平 = 2*vy0/g*vx ≈ 196px)
"""
from __future__ import annotations

import heapq
import math
from dataclasses import dataclass, field


@dataclass
class JumpParams:
    walk_speed: float = 0.125   # px/ms 水平移速
    jump_vy0: float = 0.55      # px/ms 起跳垂直初速
    gravity: float = 0.0007     # px/ms^2 重力
    landing_tol: float = 6.0    # px 落点判定容差

    @property
    def max_height(self) -> float:
        return self.jump_vy0 ** 2 / (2 * self.gravity)

    @property
    def max_distance(self) -> float:
        return 2 * self.jump_vy0 / self.gravity * self.walk_speed


@dataclass(frozen=True)
class Foothold:
    id: int
    x1: float
    y1: float
    x2: float
    y2: float
    layer: int = 0
    prev: int = 0
    next: int = 0

    @property
    def horizontal(self) -> bool:
        return abs(self.y1 - self.y2) < 1e-6

    @property
    def xmin(self) -> float:
        return min(self.x1, self.x2)

    @property
    def xmax(self) -> float:
        return max(self.x1, self.x2)

    @property
    def y(self) -> float:
        return self.y1

    @property
    def mid(self) -> tuple[float, float]:
        return ((self.x1 + self.x2) / 2, (self.y1 + self.y2) / 2)


def _on_segment(fh: Foothold, x: float, y: float, tol: float) -> bool:
    if fh.horizontal:
        return fh.xmin - tol <= x <= fh.xmax + tol and abs(y - fh.y) <= tol
    # 垂直段(墙): 不判定落点
    return False


def jump_reaches(a: Foothold, b: Foothold, p: JumpParams) -> tuple[bool, float]:
    """判断站在平台 a 上能否跳到平台 b; 返回 (可达, 飞行时间ms)。有向: 上跳/下跳轨迹不同。"""
    if not a.horizontal or not b.horizontal:
        return False, 0.0
    dy = b.y - a.y  # 游戏坐标: y 越小越靠上; dy<0 表示 b 在 a 上方
    if dy < 0 and -dy > p.max_height + p.landing_tol:
        return False, 0.0  # 向上跳超过最大跳高
    # 起跳点: a 上靠近 b 的一端
    if b.xmax < a.xmin:  # b 在左侧
        x0 = a.xmin
        vx = -p.walk_speed
    elif b.xmin > a.xmax:  # b 在右侧
        x0 = a.xmax
        vx = p.walk_speed
    else:  # 水平重叠: 原地跳即可
        x0 = (max(a.xmin, b.xmin) + min(a.xmax, b.xmax)) / 2
        vx = 0.0
    # 采样区间: 回到起跳高度的时间, 以及落到目标高度所需时间(向下跳更长)的最大值
    t_flight = 2 * p.jump_vy0 / p.gravity
    t_end = max(t_flight, math.sqrt(2 * abs(dy) / p.gravity) + t_flight)
    y0 = a.y
    steps = 96
    for i in range(steps + 1):
        t = t_end * i / steps
        x = x0 + vx * t
        y = y0 - p.jump_vy0 * t + 0.5 * p.gravity * t * t
        if _on_segment(b, x, y, p.landing_tol):
            return True, t
    return False, 0.0


@dataclass
class PlanStep:
    fh: int
    action: str  # walk / jump / climb


class FootholdGraph:
    def __init__(self, footholds: list[Foothold], params: JumpParams | None = None,
                 ropes: list = None, ladders: list = None):
        self.p = params or JumpParams()
        self.fhs: dict[int, Foothold] = {f.id: f for f in footholds}
        self.adj: dict[int, list[tuple[int, str]]] = {f.id: [] for f in footholds}
        # 行走链
        for f in footholds:
            if f.prev in self.fhs:
                self.adj[f.id].append((f.prev, "walk"))
            if f.next in self.fhs:
                self.adj[f.id].append((f.next, "walk"))
        # 跳跃边(水平平台两两判定; 粗筛: 高度差 ≤ 最大跳高, 水平距 ≤ 最大射程*1.3, 方向分别判定)
        horiz = [f for f in footholds if f.horizontal]
        for i, a in enumerate(horiz):
            for b in horiz[i + 1:]:
                dy = b.y - a.y
                if dy < 0 and -dy > self.p.max_height + self.p.landing_tol:
                    continue  # 向上跳超过最大跳高, 不可能
                dx = min(abs(a.xmin - b.xmax), abs(a.xmax - b.xmin),
                         abs(a.xmin - b.xmin), abs(a.xmax - b.xmax))
                if dx > self.p.max_distance * 1.3:
                    continue
                ok_ab, _ = jump_reaches(a, b, self.p)
                ok_ba, _ = jump_reaches(b, a, self.p)
                if ok_ab:
                    self.adj[a.id].append((b.id, "jump"))
                if ok_ba:
                    self.adj[b.id].append((a.id, "jump"))
        # 攀爬边(绳/梯): 连接 x 落在平台范围内的平台对, 高度在绳梯范围内
        for rope in (ropes or []):
            self._add_climb(rope.get("x", 0), rope.get("y1", 0), rope.get("y2", 0))
        for lad in (ladders or []):
            self._add_climb(lad.get("x", 0), lad.get("y1", 0), lad.get("y2", 0))

    def _add_climb(self, x: float, y1: float, y2: float):
        lo, hi = min(y1, y2), max(y1, y2)
        cand = [f for f in self.fhs.values() if f.horizontal
                and f.xmin - 4 <= x <= f.xmax + 4 and lo - 4 <= f.y <= hi + 4]
        for i, a in enumerate(cand):
            for b in cand[i + 1:]:
                self.adj[a.id].append((b.id, "climb"))
                self.adj[b.id].append((a.id, "climb"))

    def plan(self, start: int, goal: int) -> list[PlanStep]:
        """A* 最短路径; 返回 [PlanStep...] 或 [] (不可达)。"""
        if start not in self.fhs or goal not in self.fhs:
            return []
        gx, gy = self.fhs[goal].mid
        h = lambda fh: math.hypot(fh.mid[0] - gx, fh.mid[1] - gy)
        openq = [(h(self.fhs[start]), 0, start)]
        gscore = {start: 0.0}
        came: dict[int, tuple[int, str]] = {}
        closed = set()
        while openq:
            _, g, cur = heapq.heappop(openq)
            if cur in closed:
                continue
            closed.add(cur)
            if cur == goal:
                path = []
                while cur != start:
                    prev, act = came[cur]
                    path.append(PlanStep(fh=cur, action=act))
                    cur = prev
                path.append(PlanStep(fh=start, action="start"))
                return list(reversed(path))
            for nxt, act in self.adj.get(cur, []):
                if nxt in closed:
                    continue
                fh = self.fhs[nxt]
                step_cost = 1.0 if act == "walk" else 2.0 if act == "jump" else 3.0
                ng = g + step_cost
                if ng < gscore.get(nxt, math.inf):
                    gscore[nxt] = ng
                    came[nxt] = (cur, act)
                    heapq.heappush(openq, (ng + h(fh), ng, nxt))
        return []


def build_from_rows(rows: list[dict], params: JumpParams | None = None,
                    ropes: list = None, ladders: list = None) -> FootholdGraph:
    return FootholdGraph(
        [Foothold(id=int(r["id"]), x1=float(r["x1"]), y1=float(r["y1"]),
                  x2=float(r["x2"]), y2=float(r["y2"]),
                  layer=int(r.get("layer") or 0), prev=int(r.get("prev") or 0),
                  next=int(r.get("next") or 0)) for r in rows],
        params, ropes, ladders)


def load_map(db, map_id: int) -> tuple[list[dict], list, list]:
    """从 sqlite 读取某地图的 footholds/ropes/ladders 行。db 可为连接或路径。"""
    import sqlite3
    conn = db if isinstance(db, sqlite3.Connection) else sqlite3.connect(str(db))
    try:
        fhs = [dict(zip(("id", "x1", "y1", "x2", "y2", "layer", "prev", "next"), r))
               for r in conn.execute(
                   "SELECT id,x1,y1,x2,y2,layer,prev,next FROM footholds WHERE map_id=?",
                   (map_id,)).fetchall()]
        ropes = [{"x": r[0], "y1": r[1], "y2": r[2]} for r in conn.execute(
            "SELECT x,y1,y2 FROM ropes WHERE map_id=?", (map_id,)).fetchall()]
        ladders = [{"x": r[0], "y1": r[1], "y2": r[2]} for r in conn.execute(
            "SELECT x,y1,y2 FROM ladders WHERE map_id=?", (map_id,)).fetchall()]
        return fhs, ropes, ladders
    finally:
        if not isinstance(db, sqlite3.Connection):
            conn.close()
