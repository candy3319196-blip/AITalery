"""感知快照：capture + bars → GameState。

阶段 1 用真实截屏接入；现在用合成画面即可完成集成测试。
区域坐标（hp_bar/mp_bar）在阶段 0 用真实截图校准后写入 config。
"""
from __future__ import annotations

from dataclasses import dataclass, field

from bot.perception.bars import fill_ratio


@dataclass
class GameState:
    hp: float = 1.0            # 0~1
    mp: float = 1.0            # 0~1
    hp_region: tuple = ()
    mp_region: tuple = ()
    image_size: tuple = ()
    raw: dict = field(default_factory=dict)


def snapshot(image, regions: dict, sample_rows=None) -> GameState:
    """对整帧图像按区域读血蓝条，返回 GameState。

    image: PIL.Image（来自 capture.capture_rect；测试时可传合成图）
    regions: {"hp_bar": [x, y, w, h], "mp_bar": [x, y, w, h]}
    """
    state = GameState(image_size=image.size)
    hp_r = regions.get("hp_bar")
    mp_r = regions.get("mp_bar")
    if hp_r:
        crop = image.crop((hp_r[0], hp_r[1], hp_r[0] + hp_r[2], hp_r[1] + hp_r[3]))
        state.hp = fill_ratio(crop, "red", sample_rows)
        state.hp_region = tuple(hp_r)
        state.raw["hp_fill"] = state.hp
    if mp_r:
        crop = image.crop((mp_r[0], mp_r[1], mp_r[0] + mp_r[2], mp_r[1] + mp_r[3]))
        state.mp = fill_ratio(crop, "blue", sample_rows)
        state.mp_region = tuple(mp_r)
        state.raw["mp_fill"] = state.mp
    return state
