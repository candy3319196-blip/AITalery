"""从 maplestory.io 抓取 GMS v83 每张地图的几何数据 -> wz_data/maple.sqlite
同时保存:
- 小地图(miniMap.canvas, base64 PNG) -> assets/minimaps/{id}.png  (全部地图, 每图~10KB)
- 全图渲染(/render, PNG)         -> assets/renders/{id}.png   (默认维多利亚岛+新手岛子集, ~1MB/张)
供视觉定位/小地图匹配做参照模板。

接口: /api/GMS/83/map/{id} 返回 portals / footholds / npcs / mobs / ladderRopes / miniMap / returnMap
- portals    -> portals 表 + map_edges(跨图导航边)
- footholds  -> footholds 表(平台几何)
- ladderRopes-> ropes/ladders 表(绳=isLadder:False, 梯=True)
- npcs/mobs  -> life 表(站位/刷怪点)
- returnMap  -> maps.return_map

支持断点续传: 需要的产物齐全的地图自动跳过。
用法:
  py tools/wz_import/fetch_mapdata.py [--db ...] [--only 100000000,104040000] [--delay 0.3]
                                      [--renders none|victoria|all] [--no-minimaps]
"""
from __future__ import annotations

import argparse
import base64
import json
import sqlite3
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
BASE = "https://maplestory.io/api/GMS/83/map"
PLACEHOLDER_MAP = 999999999  # API 的"无目标"占位图
SKIP_FILE = ROOT / "wz_data" / "skip_404.txt"  # 详情接口不存在的地图 id
RENDER_DIR = ROOT / "assets" / "renders"
MINIMAP_DIR = ROOT / "assets" / "minimaps"
UA = {"User-Agent": "ai-maple/0.1"}


def get_json(url: str, retries: int = 4):
    """404 返回 None(该图详情不存在), 其他错误重试。"""
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if i == retries - 1:
                raise
            time.sleep(2 ** i)
        except Exception as e:
            if i == retries - 1:
                raise
            time.sleep(2 ** i)


def get_bytes(url: str, retries: int = 2) -> bytes | None:
    """下载二进制(PNG), 失败返回 None。"""
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read()
        except Exception:
            if i == retries - 1:
                return None
            time.sleep(2 ** i)
    return None


def import_map(db: sqlite3.Connection, map_id: int, data: dict,
               save_minimap: bool) -> str:
    db.execute("INSERT OR IGNORE INTO maps(map_id) VALUES(?)", (map_id,))
    if isinstance(data.get("returnMap"), int):
        db.execute("UPDATE maps SET return_map=? WHERE map_id=?", (data["returnMap"], map_id))
    img_saved = False
    if save_minimap:
        mm = data.get("miniMap") or {}
        canvas = mm.get("canvas") if isinstance(mm, dict) else None
        if canvas:
            MINIMAP_DIR.mkdir(parents=True, exist_ok=True)
            png_path = MINIMAP_DIR / f"{map_id}.png"
            if not png_path.exists():
                try:
                    png_path.write_bytes(base64.b64decode(canvas))
                    img_saved = True
                except Exception:
                    pass

    n_portal = n_fh = n_npc = n_mob = 0
    for i, p in enumerate(data.get("portals") or []):
        if not p:
            continue
        to_map = p.get("toMap")
        if to_map == PLACEHOLDER_MAP or to_map is None:
            to_map = None
        db.execute(
            "INSERT OR REPLACE INTO portals(map_id,seq,name,type,x,y,to_map,to_portal)"
            " VALUES(?,?,?,?,?,?,?,?)",
            (map_id, i, str(p.get("portalName") or ""), int(p.get("type") or 0),
             int(p.get("x") or 0), int(p.get("y") or 0), to_map,
             str(p.get("toName") or "")))
        n_portal += 1
        if to_map:
            db.execute(
                "INSERT OR IGNORE INTO map_edges(from_map,portal,to_map,cost)"
                " VALUES(?,?,?,1.0)",
                (map_id, str(p.get("portalName") or ""), int(to_map)))

    for fh in (data.get("footholds") or {}).values():
        if not fh:
            continue
        db.execute(
            "INSERT OR REPLACE INTO footholds(map_id,id,x1,y1,x2,y2,layer,prev,next)"
            " VALUES(?,?,?,?,?,?,?,?,?)",
            (map_id, int(fh["id"]), int(fh.get("x1") or 0), int(fh.get("y1") or 0),
             int(fh.get("x2") or 0), int(fh.get("y2") or 0),
             int(fh.get("layerId") or 0), int(fh.get("prev") or 0), int(fh.get("next") or 0)))
        n_fh += 1

    for item in data.get("npcs") or []:
        if not item or not item.get("id"):
            continue
        db.execute(
            "INSERT OR REPLACE INTO life(map_id,type,id,x,y,fh,cy,rx0,rx1,mobtime)"
            " VALUES(?,?,?,?,?,?,?,?,?,?)",
            (map_id, "n", int(item["id"]), int(item.get("x") or 0), int(item.get("y") or 0),
             int(item.get("footholdId") or 0), 0, 0, 0, 0))
        n_npc += 1
    for item in data.get("mobs") or []:
        if not item or not item.get("id"):
            continue
        db.execute(
            "INSERT OR REPLACE INTO life(map_id,type,id,x,y,fh,cy,rx0,rx1,mobtime)"
            " VALUES(?,?,?,?,?,?,?,?,?,?)",
            (map_id, "m", int(item["id"]), int(item.get("x") or 0), int(item.get("y") or 0),
             int(item.get("footholdId") or 0), 0, 0, 0, 0))
        n_mob += 1
    n_rope = n_lad = 0
    for i, lr in enumerate(data.get("ladderRopes") or []):
        if not lr:
            continue
        is_ladder = bool(lr.get("isLadder"))
        table = "ladders" if is_ladder else "ropes"
        db.execute(
            f"INSERT OR REPLACE INTO {table}(map_id,id,x,y1,y2) VALUES(?,?,?,?,?)",
            (map_id, i, int(lr.get("x") or 0), int(lr.get("y1") or 0), int(lr.get("y2") or 0)))
        if is_ladder:
            n_lad += 1
        else:
            n_rope += 1
    db.commit()
    return (f"portal={n_portal} fh={n_fh} npc={n_npc} mob={n_mob}"
            f" rope={n_rope} lad={n_lad}" + (" img" if img_saved else ""))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=str(ROOT / "wz_data" / "maple.sqlite"))
    ap.add_argument("--only", default="", help="逗号分隔的地图 id 列表(调试用)")
    ap.add_argument("--delay", type=float, default=0.3)
    ap.add_argument("--renders", default="victoria", choices=["none", "victoria", "all"],
                    help="全图渲染范围: none 不下载 / victoria 新手岛+维多利亚岛 / all 全部")
    ap.add_argument("--no-minimaps", action="store_true", help="不保存小地图")
    args = ap.parse_args()

    def in_render_subset(mid: int) -> bool:
        if args.renders == "all":
            return True
        if args.renders == "victoria":
            return mid < 110000000  # 新手岛(0~60000, 1000000~) + 维多利亚岛(100000000~109999999)
        return False

    db = sqlite3.connect(args.db)
    if args.only:
        ids = [int(x) for x in args.only.split(",") if x.strip()]
    else:
        ids = [r[0] for r in db.execute(
            "SELECT map_id FROM maps ORDER BY map_id").fetchall()]

    done_fh = {r[0] for r in db.execute(
        "SELECT DISTINCT map_id FROM footholds").fetchall()}
    skipped = set()
    if SKIP_FILE.exists():
        skipped = {int(x) for x in SKIP_FILE.read_text().split() if x.strip().isdigit()}

    def have_render(mid: int) -> bool:
        return (RENDER_DIR / f"{mid}.png").exists()

    def have_minimap(mid: int) -> bool:
        return (MINIMAP_DIR / f"{mid}.png").exists()

    todo = []
    for i in ids:
        if i in skipped:
            continue
        if i in done_fh and (args.no_minimaps or have_minimap(i)) \
                and (not in_render_subset(i) or have_render(i)):
            continue
        todo.append(i)
    print(f"总地图 {len(ids)}, 完整跳过 {len(ids) - len(todo)}, 待处理 {len(todo)}"
          f" | 渲染范围={args.renders}", flush=True)

    ok = fail = skip = 0
    t0 = time.time()
    for k, mid in enumerate(todo, 1):
        try:
            data = get_json(f"{BASE}/{mid}")
            if data is None:
                with SKIP_FILE.open("a", encoding="utf-8") as f:
                    f.write(f"{mid}\n")
                skip += 1
                time.sleep(args.delay)
                continue
            info = import_map(db, mid, data, save_minimap=not args.no_minimaps)
            # 全图渲染(子集内, 单独请求)
            if in_render_subset(mid) and not have_render(mid):
                png = get_bytes(f"{BASE}/{mid}/render")
                if png and png[:4] == b"\x89PNG":
                    RENDER_DIR.mkdir(parents=True, exist_ok=True)
                    (RENDER_DIR / f"{mid}.png").write_bytes(png)
                    info += " render"
            ok += 1
            if k % 50 == 0 or k == len(todo):
                el = time.time() - t0
                print(f"[{k}/{len(todo)}] map={mid} {info} | 成功={ok} 失败={fail} 跳过={skip}"
                      f" | 用时 {el:.0f}s", flush=True)
            time.sleep(args.delay)
        except Exception as e:
            fail += 1
            db.rollback()
            print(f"[{k}/{len(todo)}] map={mid} 失败: {repr(e)[:100]}", flush=True)
            time.sleep(2.0)
    print(f"完成: 成功={ok} 失败={fail} 跳过={skip}", flush=True)
    print("库内:", db.execute("SELECT COUNT(DISTINCT map_id) FROM footholds").fetchone()[0],
          "图有平台数据,", db.execute("SELECT COUNT(*) FROM map_edges").fetchone()[0],
          "条跨图边,", db.execute("SELECT COUNT(*) FROM life").fetchone()[0], "个站位/刷怪点,",
          db.execute("SELECT COUNT(*) FROM ropes").fetchone()[0], "绳,",
          db.execute("SELECT COUNT(*) FROM ladders").fetchone()[0], "梯")
    if not args.no_minimaps:
        n = len(list(MINIMAP_DIR.glob("*.png"))) if MINIMAP_DIR.exists() else 0
        print(f"小地图: {n} 张 (assets/minimaps/)")
    if args.renders != "none":
        n = len(list(RENDER_DIR.glob("*.png"))) if RENDER_DIR.exists() else 0
        print(f"全图渲染: {n} 张 (assets/renders/)")
    db.close()


if __name__ == "__main__":
    main()
