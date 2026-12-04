"""校验 assets 下 PNG 资产完整性: 魔数 + IHDR 尺寸 + 文件数。"""
import struct
from pathlib import Path

ROOT = Path(r"E:\AI_MapleStory\assets")


def png_info(p: Path):
    data = p.read_bytes()[:64]
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    w, h = struct.unpack(">II", data[16:24])
    return w, h


for sub, n in (("minimaps", 3019), ("renders", 584), ("mobs", None)):
    d = ROOT / sub
    files = list(d.glob("*.png")) if d.exists() else []
    bad = 0
    sizes = []
    for f in files[:200]:
        info = png_info(f)
        if not info:
            bad += 1
        else:
            sizes.append(info)
    print(f"{sub}: {len(files)} 个 PNG, 抽查前200个损坏={bad}, 尺寸示例={sizes[:3]}")
gifs = list((ROOT / "mobs").glob("*.gif")) if (ROOT / "mobs").exists() else []
ok = sum(1 for g in gifs[:100] if g.read_bytes()[:6] in (b"GIF87a", b"GIF89a"))
print(f"mobs GIF: {len(gifs)} 个, 抽查前100个有效={ok}")
