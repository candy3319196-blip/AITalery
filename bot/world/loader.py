"""WZ 数据加载：从 sqlite（wz_data/maple.sqlite，表结构见 docs/WZ数据设计.md）
读取地图/传送门/刷怪点，并构建 MapGraph。

无真实 WZ 数据时，可用合成库完成测试；真实数据阶段 0 灌入。
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

from bot.world.graph import Edge, MapGraph


def _execute(db, sql: str, params: tuple = ()) -> list[tuple]:
    """db 可为 sqlite3.Connection 或路径；路径则用完即关。"""
    conn = db if isinstance(db, sqlite3.Connection) else sqlite3.connect(str(db))
    try:
        return conn.execute(sql, params).fetchall()
    finally:
        if not isinstance(db, sqlite3.Connection):
            conn.close()


def load_graph(db) -> MapGraph:
    rows = _execute(db, "SELECT from_map, portal, to_map, cost FROM map_edges")
    edges = [
        Edge(from_map=r[0], to_map=r[2], portal=r[1] or "", cost=float(r[3] or 1.0))
        for r in rows
    ]
    return MapGraph(edges)


def portal_info(db, map_id: int) -> list[dict]:
    rows = _execute(
        db,
        "SELECT name, type, x, y, to_map, to_portal FROM portals WHERE map_id = ?",
        (map_id,),
    )
    return [
        {"name": r[0], "type": r[1], "x": r[2], "y": r[3],
         "to_map": r[4], "to_portal": r[5]}
        for r in rows
    ]


def life_on_map(db, map_id: int, kind: str = "mob") -> list[dict]:
    rows = _execute(
        db,
        "SELECT id, name, x, y, fh, mobtime FROM life WHERE map_id = ? AND type = ?",
        (map_id, kind),
    )
    return [
        {"id": r[0], "name": r[1], "x": r[2], "y": r[3], "fh": r[4], "mobtime": r[5]}
        for r in rows
    ]
