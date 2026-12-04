"""wz_data/maple.sqlite 查询 CLI —— 知识库/调试的统一入口

用法:
  py -m bot.world.cli stats                    库内统计
  py -m bot.world.cli map <map_id>             地图信息(名称/回城图)
  py -m bot.world.cli portals <map_id>         传送门列表
  py -m bot.world.cli life <map_id> [m|n]      刷怪点/NPC
  py -m bot.world.cli mob <mob_id>             怪物属性
  py -m bot.world.cli mob-maps <mob_id>        怪物出没地图
  py -m bot.world.cli mobs-on <map_id>         该图有哪些怪(属性)
  py -m bot.world.cli route <from> <to>        跨图路线(传送门序列)
  py -m bot.world.cli path <map_id> <fh_a> <fh_b>  单图寻路(平台序列+动作)
  py -m bot.world.cli search-map <关键词>      按地图名检索
  py -m bot.world.cli search-mob <关键词>      按怪物名检索
"""
from __future__ import annotations

import argparse
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
DB = ROOT / "wz_data" / "maple.sqlite"

from bot.world.graph import MapGraph
from bot.world.loader import load_graph, life_on_map, portal_info


def _conn():
    if not DB.exists():
        sys.exit(f"数据库不存在: {DB} —— 先运行 tools/wz_import/import_wz.py")
    return sqlite3.connect(str(DB))


def cmd_stats(db, _):
    def n(sql):
        return db.execute(sql).fetchone()[0]
    named = "SELECT COUNT(*) FROM maps WHERE name IS NOT NULL AND name!=''"
    print(f"地图: {n('SELECT COUNT(*) FROM maps')}  怪物: {n('SELECT COUNT(*) FROM mobs')}"
          f"  NPC: {n('SELECT COUNT(*) FROM npcs')}  技能: {n('SELECT COUNT(*) FROM skills')}")
    print(f"平台: {n('SELECT COUNT(*) FROM footholds')}  传送门: {n('SELECT COUNT(*) FROM portals')}"
          f"  刷怪/NPC点: {n('SELECT COUNT(*) FROM life')}  跨图边: {n('SELECT COUNT(*) FROM map_edges')}")
    print(f"有名字的地图: {n(named)}")


def cmd_map(db, args):
    row = db.execute("SELECT * FROM maps WHERE map_id=?", (args.id,)).fetchone()
    if not row:
        sys.exit(f"未找到地图 {args.id}")
    cols = [d[0] for d in db.execute("SELECT * FROM maps LIMIT 1").description]
    for c, v in zip(cols, row):
        if v not in (None, ""):
            print(f"{c}: {v}")


def cmd_portals(db, args):
    for p in portal_info(db, args.id):
        print(p)


def cmd_life(db, args):
    kind = args.kind or "m"
    for r in life_on_map(db, args.id, kind):
        print(r)


def cmd_mob(db, args):
    row = db.execute("SELECT * FROM mobs WHERE mob_id=?", (args.id,)).fetchone()
    if not row:
        sys.exit(f"未找到怪物 {args.id}")
    cols = [d[0] for d in db.execute("SELECT * FROM mobs LIMIT 1").description]
    print({c: v for c, v in zip(cols, row) if v not in (None, "")})


def cmd_mobs_on(db, args):
    rows = db.execute(
        "SELECT m.mob_id, m.name, m.level, m.hp, m.exp FROM life l"
        " JOIN mobs m ON m.mob_id=l.id WHERE l.map_id=? AND l.type='m'", (args.id,)).fetchall()
    if not rows:
        print("(该图无刷怪点数据)")
    for r in rows:
        print(r)


def cmd_route(db, args):
    g: MapGraph = load_graph(db)
    cost, steps = g.route_with_portals(args.frm, args.to)
    if not steps and args.frm != args.to:
        sys.exit(f"{args.frm} -> {args.to} 不可达(可能缺传送门数据)")
    print(f"总代价: {cost}")
    for u, portal, v in steps:
        un = db.execute("SELECT name FROM maps WHERE map_id=?", (u,)).fetchone()
        vn = db.execute("SELECT name FROM maps WHERE map_id=?", (v,)).fetchone()
        print(f"  {u} {un[0] if un else ''} --[{portal}]--> {v} {vn[0] if vn else ''}")


def cmd_search(db, args, table, id_col):
    kw = args.kw
    rows = db.execute(
        f"SELECT {id_col}, name FROM {table} WHERE name LIKE ? ORDER BY {id_col} LIMIT 30",
        (f"%{kw}%",)).fetchall()
    for r in rows:
        print(r)
    if not rows:
        print("无结果")


def cmd_mob_maps(db, args):
    rows = db.execute(
        "SELECT m.map_id, mp.name, mp.street FROM mob_maps m"
        " LEFT JOIN maps mp ON mp.map_id=m.map_id WHERE m.mob_id=? ORDER BY m.map_id",
        (args.id,)).fetchall()
    if not rows:
        print("(无出没记录)")
    for r in rows:
        print(f"  {r[0]} {r[1] or ''} [{r[2] or ''}]")


def cmd_path(db, args):
    from bot.world.pathfind import build_from_rows, load_map
    fhs, ropes, ladders = load_map(db, args.id)
    if not fhs:
        sys.exit(f"地图 {args.id} 无平台数据")
    g = build_from_rows(fhs, ropes=ropes, ladders=ladders)
    path = g.plan(args.frm, args.to)
    if not path:
        print("不可达")
        return
    for s in path:
        fh = g.fhs[s.fh]
        print(f"  fh={s.fh} ({fh.x1},{fh.y1})-({fh.x2},{fh.y2})  [{s.action}]")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=None, help="sqlite 路径, 默认 wz_data/maple.sqlite")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("stats")
    p = sub.add_parser("map"); p.add_argument("id", type=int)
    p = sub.add_parser("portals"); p.add_argument("id", type=int)
    p = sub.add_parser("life"); p.add_argument("id", type=int); p.add_argument("kind", nargs="?", default="m")
    p = sub.add_parser("mob"); p.add_argument("id", type=int)
    p = sub.add_parser("mob-maps"); p.add_argument("id", type=int)
    p = sub.add_parser("mobs-on"); p.add_argument("id", type=int)
    p = sub.add_parser("route"); p.add_argument("frm", type=int); p.add_argument("to", type=int)
    p = sub.add_parser("path"); p.add_argument("id", type=int); p.add_argument("frm", type=int); p.add_argument("to", type=int)
    p = sub.add_parser("search-map"); p.add_argument("kw")
    p = sub.add_parser("search-mob"); p.add_argument("kw")
    args = ap.parse_args()
    if args.db:
        global DB
        DB = Path(args.db)
    db = _conn()
    dispatch = {
        "stats": cmd_stats, "map": cmd_map, "portals": cmd_portals,
        "life": cmd_life, "mob": cmd_mob, "mobs-on": cmd_mobs_on, "route": cmd_route,
        "path": cmd_path, "mob-maps": cmd_mob_maps,
        "search-map": lambda d, a: cmd_search(d, a, "maps", "map_id"),
        "search-mob": lambda d, a: cmd_search(d, a, "mobs", "mob_id"),
    }
    try:
        dispatch[args.cmd](db, args)
    finally:
        db.close()


if __name__ == "__main__":
    main()
