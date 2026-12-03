"""截屏管线冒烟测试：定位前台窗口 + 截屏 + 存图（assets/replays/capture_smoke.png）。"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from bot.perception.capture import capture_rect, find_window  # noqa: E402


def main() -> int:
    info = find_window("")
    if info:
        print(
            f"foreground: hwnd={info.hwnd} title={info.title!r} "
            f"rect=({info.left},{info.top}) {info.width}x{info.height} visible={info.visible}"
        )
        img = capture_rect(info.left, info.top, min(info.width, 1280), min(info.height, 720))
    else:
        print("no foreground window; capturing desktop corner 400x300")
        img = capture_rect(0, 0, 400, 300)
    out = ROOT / "assets" / "replays" / "capture_smoke.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out)
    arr = np.asarray(img)
    print(f"saved {out} size={img.size} mode={img.mode} mean={arr.mean():.1f} std={arr.std():.1f}")
    if arr.std() == 0:
        print("WARNING: captured image is a single color - desktop session is likely "
              "locked/headless. Run this on an active desktop (游戏窗口可见) to verify.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
