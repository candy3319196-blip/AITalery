"""WZ 数据导入: NDJSON -> wz_data/maple.sqlite

NDJSON 契约(由 tools/wz_import 的 dump 工具产出), 每行一个叶子属性:
  {"file": "Map",  "path": "Map/Map0/100000000.img/foothold/0/0/1",
   "props": {"x1": 100, "y1": -50, ...}}
  {"file": "String", "path": "String/Mob.img/0100100/name", "props": {"_val": "Snail"}}

用法:
  py tools/wz_import/import_wz.py --ndjson out/wz.ndjson [--db wz_data/maple.sqlite] [--reset]
"""
from __future__ import annotations

import argparse
import json
import re
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
SCHEMA = Path(__file__).resolve().parent / "schema.sql"

MAP_IMG = re.compile(r"Map/Map\d+/(\d+)\.img/(.+)$")
FOOTHOLD = re.compile(r"foothold/(\d+)/(\d+)/(\d+)$")
LADDERROPE = re.compile(r"ladderRope/(\d+)$")
PORTAL = re.compile(r"portal/(\d+)$")
LIFE = re.compile(r"life/(\d+)$")
MOB_INFO = re.compile(r"Mob/(\d+)\.img/info/(\w+)$")
NPC_IMG = re.compile(r"Npc/(\d+)\.img/info")
SKILL = re.compile(r"Skill/([\w.]+)\.img/skill/(\d+)/common/maxLevel$")
STRING = re.compile(r"String/(Mob|Map|Npc|Skill|Item)\.img/(\d+)/(\w+)$")


def _val(props: dict):
    return props.get("_val")


def import_ndjson(db: sqlite3.Connection, ndjson: Path, report_every: int = 200_000) -> dict:
    counts = {"lines": 0, "maps": 0, "footholds": 0, "ropes": 0, "ladders": 0,
              "portals": 0, "life": 0, "mobs": 0, "npcs": 0, "skills": 0, "strings": 0}
    with ndjson.open(encoding="utf-8") as f:
        for line in f:
            counts["lines"] += 1
            if counts["lines"] % report_every == 0:
                print(f"  ... {counts['lines']} lines", flush=True)
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            file_, path = row.get("file", ""), row.get("path", "")
            props = row.get("props") or {}
            if not file_ or not path:
                continue

            if file_ == "String":
                m = STRING.match(path)
                if m:
                    v = _val(props)
                    if isinstance(v, str) and v:
                        db.execute(
                            "INSERT OR REPLACE INTO strings(kind,id,field,value) VALUES(?,?,?,?)",
                            (m.group(1), int(m.group(2)), m.group(3), v))
                        counts["strings"] += 1
                continue

            if file_ == "Map":
                m = MAP_IMG.match(path)
                if not m:
                    continue
                map_id, rest = int(m.group(1)), m.group(2)
                db.execute("INSERT OR IGNORE INTO maps(map_id) VALUES(?)", (map_id,))
                counts["maps"] += 1
                if rest == "info/returnMap" and _val(props) is not None:
                    db.execute("UPDATE maps SET return_map=? WHERE map_id=?",
                               (int(_val(props)), map_id))
                m2 = FOOTHOLD.match(rest)
                if m2:
                    db.execute(
                        "INSERT OR REPLACE INTO footholds(map_id,id,x1,y1,x2,y2,layer,prev,next)"
                        " VALUES(?,?,?,?,?,?,?,?,?)",
                        (map_id, int(m2.group(3)),
                         int(props.get("x1", 0)), int(props.get("y1", 0)),
                         int(props.get("x2", 0)), int(props.get("y2", 0)),
                         int(m2.group(1)), int(props.get("prev", 0)), int(props.get("next", 0))))
                    counts["footholds"] += 1
                    continue
                m2 = LADDERROPE.match(rest)
                if m2:
                    is_rope = props.get("l")  # l=0 是绳
                    table = "ropes" if is_rope == 0 else "ladders"
                    db.execute(
                        f"INSERT OR REPLACE INTO {table}(map_id,id,x,y1,y2,layer) VALUES(?,?,?,?,?,?)"
                        if table == "ropes" else
                        f"INSERT OR REPLACE INTO {table}(map_id,id,x,y1,y2) VALUES(?,?,?,?,?)",
                        (map_id, int(m2.group(1)), int(props.get("x", 0)),
                         int(props.get("y1", 0)), int(props.get("y2", 0)),
                         int(props.get("layer", 0))))
                    counts["ropes" if table == "ropes" else "ladders"] += 1
                    continue
                m2 = PORTAL.match(rest)
                if m2:
                    to_map = props.get("tm")
                    db.execute(
                        "INSERT OR REPLACE INTO portals(map_id,seq,name,type,x,y,to_map,to_portal)"
                        " VALUES(?,?,?,?,?,?,?,?)",
                        (map_id, int(m2.group(1)), str(props.get("pn", "")),
                         int(props.get("pt", 0)), int(props.get("x", 0)),
                         int(props.get("y", 0)), int(to_map) if to_map else None,
                         str(props.get("tn", ""))))
                    counts["portals"] += 1
                    if to_map:  # 跨图导航边
                        db.execute(
                            "INSERT OR IGNORE INTO map_edges(from_map,portal,to_map,cost) VALUES(?,?,?,1.0)",
                            (map_id, str(props.get("pn", "")), int(to_map)))
                    continue
                m2 = LIFE.match(rest)
                if m2:
                    typ = str(props.get("type", ""))  # 'm'/'n'
                    if typ:
                        db.execute(
                            "INSERT OR REPLACE INTO life(map_id,type,id,x,y,fh,cy,rx0,rx1,mobtime)"
                            " VALUES(?,?,?,?,?,?,?,?,?,?)",
                            (map_id, typ, int(props.get("id", 0)),
                             int(props.get("x", 0)), int(props.get("y", 0)),
                             int(props.get("fh", 0)), int(props.get("cy", 0)),
                             int(props.get("rx0", 0)), int(props.get("rx1", 0)),
                             int(props.get("mobTime", 0))))
                        counts["life"] += 1
                continue

            if file_ == "Mob":
                m = MOB_INFO.match(path)
                if m:
                    mob_id, key = int(m.group(1)), m.group(2)
                    db.execute("INSERT OR IGNORE INTO mobs(mob_id) VALUES(?)", (mob_id,))
                    if key in ("level", "maxHP", "exp", "undead", "boss"):
                        col = {"maxHP": "hp"}.get(key, key)
                        db.execute(f"UPDATE mobs SET {col}=? WHERE mob_id=?",
                                   (int(_val(props) or 0), mob_id))
                    counts["mobs"] += 1
                continue

            if file_ == "Npc":
                m = NPC_IMG.match(path)
                if m:
                    db.execute("INSERT OR IGNORE INTO npcs(npc_id) VALUES(?)", (int(m.group(1)),))
                    counts["npcs"] += 1
                continue

            if file_ == "Skill":
                m = SKILL.match(path)
                if m:
                    db.execute(
                        "INSERT OR REPLACE INTO skills(skill_id,job,max_level) VALUES(?,?,?)",
                        (int(m.group(2)), m.group(1), int(_val(props) or 0)))
                    counts["skills"] += 1
                continue
    return counts


def finalize(db: sqlite3.Connection):
    """回填名称: String.wz -> maps/mobs/npcs/skills"""
    # strings.kind + field -> 目标表列名
    FIELD_MAP = {
        ("Map", "mapName"): ("maps", "name"),
        ("Map", "streetName"): ("maps", "street"),
        ("Mob", "name"): ("mobs", "name"),
        ("Npc", "name"): ("npcs", "name"),
        ("Skill", "name"): ("skills", "name"),
    }
    for (kind_, field, value) in db.execute(
            "SELECT kind,field,value FROM strings WHERE kind IN ('Map','Mob','Npc','Skill')"):
        target = FIELD_MAP.get((kind_, field))
        if not target or not value:
            continue
        table, col = target
        db.execute(f"UPDATE {table} SET {col}=? WHERE {table[:-1]}_id=? AND ({col} IS NULL OR {col}='')",
                   (value, None))
    # 上面的批量写法不够精确, 改为逐条按 id 更新:
    for (kind_, id_, field, value) in db.execute(
            "SELECT kind,id,field,value FROM strings WHERE kind IN ('Map','Mob','Npc','Skill')"):
        target = FIELD_MAP.get((kind_, field))
        if not target or not value:
            continue
        table, col = target
        id_col = {"maps": "map_id", "mobs": "mob_id", "npcs": "npc_id", "skills": "skill_id"}[table]
        db.execute(f"UPDATE {table} SET {col}=? WHERE {id_col}=?", (value, int(id_)))
    db.commit()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ndjson", required=True, help="dump 工具产出的 NDJSON 文件")
    ap.add_argument("--db", default=str(ROOT / "wz_data" / "maple.sqlite"))
    ap.add_argument("--reset", action="store_true", help="先清空重建")
    args = ap.parse_args()

    db = sqlite3.connect(args.db)
    if args.reset:
        db.executescript(
            "DROP TABLE IF EXISTS maps; DROP TABLE IF EXISTS footholds;"
            " DROP TABLE IF EXISTS portals; DROP TABLE IF EXISTS ropes;"
            " DROP TABLE IF EXISTS ladders; DROP TABLE IF EXISTS life;"
            " DROP TABLE IF EXISTS mobs; DROP TABLE IF EXISTS npcs;"
            " DROP TABLE IF EXISTS skills; DROP TABLE IF EXISTS quests;"
            " DROP TABLE IF EXISTS map_edges; DROP TABLE IF EXISTS strings;")
    db.executescript(SCHEMA.read_text(encoding="utf-8"))
    db.execute("BEGIN")
    counts = import_ndjson(db, Path(args.ndjson))
    db.commit()
    finalize(db)
    print("导入完成:", json.dumps(counts, ensure_ascii=False))
    print("统计:", db.execute("SELECT COUNT(*) FROM maps").fetchone()[0], "地图,",
          db.execute("SELECT COUNT(*) FROM mobs").fetchone()[0], "怪物,",
          db.execute("SELECT COUNT(*) FROM map_edges").fetchone()[0], "跨图边,",
          db.execute("SELECT COUNT(*) FROM footholds").fetchone()[0], "平台")
    db.close()


if __name__ == "__main__":
    main()
