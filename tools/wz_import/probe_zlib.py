"""暴力探测 TaleryMS Data/*.img 的解压参数:
字节偏移 x 位偏移 x zlib wbits 组合, 解出以 0x73 开头的 WZ 镜像内容即为命中。
"""
import zlib
import sys
from pathlib import Path

path = sys.argv[1] if len(sys.argv) > 1 else r"E:\AI_MapleStory\TaleryMS\Data\Mob\0000054.img"
data = Path(path).read_bytes()
print(f"file={path} size={len(data)}")


def try_combo(off: int, bit: int, wbits: int) -> bytes | None:
    shifted = bytearray()
    mask = (1 << bit) - 1
    prev = 0
    for i in range(off, len(data)):
        b = data[i]
        shifted.append(((b >> bit) | (prev << (8 - bit))) & 0xFF)
        prev = b & mask
    try:
        return zlib.decompressobj(wbits).decompress(bytes(shifted))
    except Exception:
        return None


# wbits: -15..-9 (raw deflate), 9..15 (zlib), 25..31 (gzip)
hits = []
for wbits in list(range(9, 16)) + [-x for x in range(9, 16)]:
    for off in range(0, 12):
        for bit in range(0, 8):
            out = try_combo(off, bit, wbits)
            if out and out[:1] == b"\x73":
                hits.append((off, bit, wbits, len(out), out[:20]))
                print(f"HIT: off={off} bit={bit} wbits={wbits} out_len={len(out)} head={out[:20]!r}")

if not hits:
    print("无命中。打印各偏移第一个可解压组合的头部(辅助判断):")
    for off in range(0, 12):
        for wbits in [-15, 15]:
            for bit in range(8):
                out = try_combo(off, bit, wbits)
                if out and len(out) > 8:
                    print(f"  off={off} bit={bit} wbits={wbits} len={len(out)} head={out[:16]!r}")
                    break
            else:
                continue
            break
