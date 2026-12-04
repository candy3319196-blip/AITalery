import urllib.request

UA = {"User-Agent": "ai-maple/0.1"}
for ep in ("mob/100100/render/stand", "mob/100100/render/stand/0",
           "mob/100100/render/animated/stand", "mob/100100/render/move/0"):
    url = f"https://maplestory.io/api/GMS/83/{ep}"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
            data = r.read()
            ct = r.headers.get("Content-Type")
            print(f"{ep}: {r.status} {ct} {len(data)}B 头: {data[:8].hex()}")
    except Exception as e:
        print(f"{ep}: {type(e).__name__} {getattr(e, 'code', '')}")
