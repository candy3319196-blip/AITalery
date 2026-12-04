"""抓取怪物图库与属性 -> wz_data/maple.sqlite + assets/mobs/

每个怪物(共约 1600 个):
- 贴图: assets/mobs/{id}.png (stand/0 单帧) + {id}.gif (stand 动画), 供检测器训练/模板匹配/人工核对
- 属性补全: meta.maxHP/exp/level/isUndead -> mobs 表
- 出没地图: foundAt -> mob_maps 表("打什么怪去什么图")

支持断点续传(有 PNG 的怪物跳过)。
用法: py tools/wz_import/fetch_mobsprites.py [--db ...] [--only 100100,1210100] [--delay 0.3]
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
BASE = "https://maplestory.io/api/GMS/83"
MOB_DIR = ROOT / "assets" / "mobs"
SKIP_FILE = ROOT / "wz_data" / "skip_404_mobs.txt"
UA = {"User-Agent": "ai-maple/0.1"}


def get_json(url: str, retries: int = 3):
    for i in range(retries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if i == retries - 1:
                raise
            time.sleep(2 ** i)
        except Exception:
            if i == retries - 1:
                raise
            time.sleep(2 ** i)


def get_bytes(url: str, retries: int = 2) -> bytes | None:
    for i in range(retries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return r.read()
        except Exception:
            if i == retries - 1:
                return None
            time.sleep(2 ** i)
    return None


def process_mob(db: sqlite3.Connection, mob_id: int) -> str:
    detail = get_json(f"{BASE}/mob/{mob_id}")
    if detail is None:
        return "404"
    meta = detail.get("meta") or {}
    updates = {}
    for src, dst in (("level", "level"), ("maxHP", "hp"), ("exp", "exp")):
        v = meta.get(src)
        if isinstance(v, (int, float)):
            updates[dst] = int(v)
    if "isUndead" in meta:
        updates["undead"] = 1 if meta["isUndead"] else 0
    if "isBoss" in meta:
        updates["boss"] = 1 if meta["isBoss"] else 0
    if updates:
        sets = ",".join(f"{k}=?" for k in updates)
        db.execute(f"UPDATE mobs SET {sets} WHERE mob_id=?", (*updates.values(), mob_id))
    db.execute("INSERT OR IGNORE INTO mobs(mob_id) VALUES(?)", (mob_id,))
    for mid in detail.get("foundAt") or []:
        if isinstance(mid, int):
            db.execute("INSERT OR IGNORE INTO mob_maps(mob_id,map_id) VALUES(?,?)", (mob_id, mid))
    db.commit()

    MOB_DIR.mkdir(parents=True, exist_ok=True)
    saved = []
    png = MOB_DIR / f"{mob_id}.png"
    if not png.exists():
        data = get_bytes(f"{BASE}/mob/{mob_id}/render/stand/0")
        if data and data[:4] == b"\x89PNG":
            png.write_bytes(data)
            saved.append("png")
    gif = MOB_DIR / f"{mob_id}.gif"
    if not gif.exists():
        data = get_bytes(f"{BASE}/mob/{mob_id}/render/stand")
        if data and data[:6] in (b"GIF87a", b"GIF89a"):
            gif.write_bytes(data)
            saved.append("gif")
    return "+".join(saved) or "无图"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=str(ROOT / "wz_data" / "maple.sqlite"))
    ap.add_argument("--only", default="", help="逗号分隔的 mob id(调试用)")
    ap.add_argument("--delay", type=float, default=0.3)
    args = ap.parse_args()

    db = sqlite3.connect(args.db)
    if args.only:
        ids = [int(x) for x in args.only.split(",") if x.strip()]
    else:
        ids = [r[0] for r in db.execute("SELECT mob_id FROM mobs ORDER BY mob_id").fetchall()]

    skipped = set()
    if SKIP_FILE.exists():
        skipped = {int(x) for x in SKIP_FILE.read_text().split() if x.strip().isdigit()}

    def done(mid: int) -> bool:
        return (MOB_DIR / f"{mid}.png").exists()

    todo = [i for i in ids if i not in skipped and not done(i)]
    print(f"总怪物 {len(ids)}, 已有图 {len(ids) - len(todo)}, 待抓 {len(todo)}", flush=True)

    ok = fail = skip = 0
    t0 = time.time()
    for k, mid in enumerate(todo, 1):
        try:
            info = process_mob(db, mid)
            if info == "404":
                with SKIP_FILE.open("a", encoding="utf-8") as f:
                    f.write(f"{mid}\n")
                skip += 1
            else:
                ok += 1
            if k % 50 == 0 or k == len(todo):
                el = time.time() - t0
                print(f"[{k}/{len(todo)}] mob={mid} {info} | 成功={ok} 失败={fail} 跳过={skip}"
                      f" | 用时 {el:.0f}s", flush=True)
            time.sleep(args.delay)
        except Exception as e:
            fail += 1
            db.rollback()
            print(f"[{k}/{len(todo)}] mob={mid} 失败: {repr(e)[:100]}", flush=True)
            time.sleep(2.0)
    print(f"完成: 成功={ok} 失败={fail} 跳过={skip}", flush=True)
    print("属性补全:", db.execute(
        "SELECT COUNT(*) FROM mobs WHERE hp IS NOT NULL").fetchone()[0], "个有HP,",
        db.execute("SELECT COUNT(*) FROM mob_maps").fetchone()[0], "条出没记录")
    n = len(list(MOB_DIR.glob("*.png"))) if MOB_DIR.exists() else 0
    print(f"贴图: {n} 张 PNG (assets/mobs/)")
    db.close()


if __name__ == "__main__":
    main()
