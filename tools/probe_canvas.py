import json
import urllib.request

UA = {"User-Agent": "ai-maple/0.1"}

# 1) ladderRopes 结构
req = urllib.request.Request("https://maplestory.io/api/GMS/83/map/101010100", headers=UA)
with urllib.request.urlopen(req, timeout=60) as r:
    d = json.load(r)
lr = d.get("ladderRopes") or []
print("ladderRopes 数量:", len(lr), "示例:", lr[:3])
mm = d.get("miniMap")
print("miniMap keys:", list(mm.keys()) if isinstance(mm, dict) else type(mm).__name__)
if isinstance(mm, dict):
    for k, v in mm.items():
        print("  ", k, "->", (type(v).__name__, len(v) if isinstance(v, str) else v)[:2])

# 2) 全图渲染端点
for ep in ("render", "image", "map.png"):
    url = f"https://maplestory.io/api/GMS/83/map/101010100/{ep}"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
            data = r.read()
            print(f"/{ep}: HTTP {r.status} {r.headers.get('Content-Type')} {len(data)}B 头: {data[:12].hex()}")
    except Exception as e:
        print(f"/{ep}: ERROR {repr(e)[:80]}")
