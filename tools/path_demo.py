"""演示: 真实地图单图寻路(传送门A -> 传送门B 的平台序列)"""
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bot.world.pathfind import build_from_rows, load_map

MAP_ID = int(sys.argv[1]) if len(sys.argv) > 1 else 104040000

db = sqlite3.connect(r"E:\AI_MapleStory\wz_data\maple.sqlite")
fhs, ropes, ladders = load_map(db, MAP_ID)
portals = db.execute(
    "SELECT seq,name,x,y FROM portals WHERE map_id=? ORDER BY seq", (MAP_ID,)).fetchall()
print(f"地图 {MAP_ID} 平台数={len(fhs)} 绳={len(ropes)} 梯={len(ladders)}")
print("传送门:", [(p[1], p[2], p[3]) for p in portals][:8], "...")
if len(portals) < 2:
    print("传送门不足2个, 跳过演示")
    db.close()
    sys.exit(0)

# 选距离最远的一对传送门
best_pair = max(
    ((i, j) for i in range(len(portals)) for j in range(i + 1, len(portals))),
    key=lambda ij: (portals[ij[0]][2] - portals[ij[1]][2]) ** 2
    + (portals[ij[0]][3] - portals[ij[1]][3]) ** 2)
p0, p1 = portals[best_pair[0]], portals[best_pair[1]]

def nearest_fh(x, y):
    best, bestd = None, float("inf")
    for r in fhs:
        d = min(abs(r["x1"] - x), abs(r["x2"] - x)) + abs(r["y1"] - y) * 0.2
        if d < bestd:
            bestd, best = d, r["id"]
    return best

a = nearest_fh(p0[2], p0[3])
b = nearest_fh(p1[2], p1[3])
print(f"从 {p0[1]}({p0[2]},{p0[3]}) 附近平台 fh={a} 到 {p1[1]}({p1[2]},{p1[3]}) 附近平台 fh={b}")

g = build_from_rows(fhs, ropes=ropes, ladders=ladders)
path = g.plan(a, b)
if not path:
    print("不可达(可能跳跃参数不匹配或平台不相连)")
else:
    print(f"路径 {len(path)} 步:")
    for s in path:
        fh = g.fhs[s.fh]
        print(f"  fh={s.fh} ({fh.x1},{fh.y1})-({fh.x2},{fh.y2})  [{s.action}]")
db.close()
