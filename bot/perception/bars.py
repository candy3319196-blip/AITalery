"""血蓝条读数：从裁剪出的条形图像估算填充比例。

阶段 1 接入真实截图后，用截图校准条区域坐标与阈值；
本模块只负责通用算法：给定裁剪图 + 目标颜色 → 填充比例 0~1（抗竖条纹噪声的按列统计）。
"""
from __future__ import annotations

from PIL import Image


def _red_mask(rgb) -> bool:
    r, g, b = rgb
    return r > 90 and r > g * 1.6 and r > b * 1.6 and r - b > 40


def _blue_mask(rgb) -> bool:
    r, g, b = rgb
    return b > 90 and b > r * 1.5 and b > g * 1.3


MASKS = {"red": _red_mask, "blue": _blue_mask}


def fill_ratio(image: Image.Image, color: str = "red", sample_rows=None) -> float:
    """返回目标颜色像素占整图宽度的比例（0~1）。

    - color: 'red'（HP 条）/ 'blue'（MP 条）
    - sample_rows: 采样行（默认取中间行）；血蓝条是横向条，按列判定即可抗噪声
    """
    if color not in MASKS:
        raise ValueError(f"未知颜色: {color}（支持 red/blue）")
    mask = MASKS[color]
    img = image.convert("RGB")
    w, h = img.size
    if w == 0 or h == 0:
        return 0.0
    rows = list(sample_rows) if sample_rows else [h // 2]
    rows = [r for r in rows if 0 <= r < h]
    if not rows:
        return 0.0
    px = img.load()
    hit_cols = 0
    for x in range(w):
        if any(mask(px[x, r]) for r in rows):
            hit_cols += 1
    return hit_cols / w
