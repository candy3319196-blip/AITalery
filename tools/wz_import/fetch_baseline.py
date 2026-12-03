"""从 maplestory.io 拉取 GMS v83 基线数据 -> wz_data/maple.sqlite

TaleryMS 是"大巨变(Big Bang)之前"的渐进式自定义服, 基线版本即 v83 时代;
官方基线覆盖 地图/怪物/NPC/技能 的名称与基础属性。
私服自定义内容(倍率/刷怪点/传送门改动/自制地图)需游戏内核对后,
在 docs/知识库/ 记差异, 不覆盖基线库。

用法:
  py tools/wz_import/fetch_baseline.py [--db wz_data/maple.sqlite] [--reset]
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
SCHEMA = Path(__file__).resolve().parent / "schema.sql"
BASE = "https://maplestory.io/api/GMS/83"


def get(path: str):
    req = urllib.request.Request(BASE + path, headers={"User-Agent": "ai-maple/0.1"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)


def fetch_all(db: sqlite3.Connection) -> dict:
    counts = {"mobs": 0, "maps": 0, "npcs": 0, "skills": 0}

    def upsert(table, cols, row):
        keys = ",".join(cols)
        marks = ",".join("?" * len(cols))
        db.execute(f"INSERT INTO {table}({keys}) VALUES({marks}) "
                   "ON CONFLICT DO NOTHING", tuple(row.get(c) for c in cols))

    print("拉取 mobs ...", flush=True)
    for m in get("/mob"):
        upsert("mobs", ["mob_id", "name", "level", "boss"],
               {"mob_id": m.get("id"), "name": (m.get("name") or "").strip(),
                "level": m.get("level"), "boss": 1 if m.get("isBoss") else 0})
        counts["mobs"] += 1
    print(f"  {counts['mobs']} 个", flush=True)

    print("拉取 maps ...", flush=True)
    for m in get("/map"):
        upsert("maps", ["map_id", "name", "street"],
               {"map_id": m.get("id"), "name": (m.get("name") or "").strip(),
                "street": (m.get("streetName") or "").strip()})
        counts["maps"] += 1
    print(f"  {counts['maps']} 个", flush=True)

    for kind, table in (("npc", "npcs"), ("skill", "skills")):
        try:
            print(f"拉取 {kind}s ...", flush=True)
            data = get(f"/{kind}")
        except Exception as e:
            print(f"  跳过({e})", flush=True)
            continue
        for item in data:
            if kind == "npc":
                upsert(table, ["npc_id", "name"],
                       {"npc_id": item.get("id"), "name": (item.get("name") or "").strip()})
                counts["npcs"] += 1
            else:
                # skill 列表字段以 API 返回为准, 兼容多种形态
                upsert(table, ["skill_id", "name", "job"],
                       {"skill_id": item.get("id") or item.get("skillId"),
                        "name": (item.get("name") or "").strip(), "job": item.get("job")})
                counts["skills"] += 1
        print(f"  {counts[kind + 's']} 个", flush=True)
    return counts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=str(ROOT / "wz_data" / "maple.sqlite"))
    ap.add_argument("--reset", action="store_true")
    args = ap.parse_args()

    db = sqlite3.connect(args.db)
    if args.reset:
        for t in ("maps", "footholds", "portals", "ropes", "ladders", "life",
                  "mobs", "npcs", "skills", "quests", "map_edges", "strings"):
            db.execute(f"DROP TABLE IF EXISTS {t}")
    db.executescript(SCHEMA.read_text(encoding="utf-8"))
    db.execute("BEGIN")
    counts = fetch_all(db)
    db.commit()
    print("导入完成:", json.dumps(counts, ensure_ascii=False))
    print("当前库内:",
          db.execute("SELECT COUNT(*) FROM maps").fetchone()[0], "地图,",
          db.execute("SELECT COUNT(*) FROM mobs").fetchone()[0], "怪物,",
          db.execute("SELECT COUNT(*) FROM npcs").fetchone()[0], "NPC,",
          db.execute("SELECT COUNT(*) FROM skills").fetchone()[0], "技能")
    db.close()


if __name__ == "__main__":
    main()
