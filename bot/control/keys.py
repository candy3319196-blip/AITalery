"""键鼠模拟。

当前：dry-run 动作记录 + 拟人化时序；真实输入阶段 1 接入（pydirectinput 惰性导入）。
"""
from __future__ import annotations

import random
import time
from dataclasses import dataclass
from typing import Optional, Sequence


@dataclass
class Action:
    ts: float
    kind: str  # press | release | sleep
    key: str = ""
    duration: float = 0.0


class KeyController:
    def __init__(
        self,
        keymap: Optional[dict] = None,
        dry_run: bool = True,
        humanize: bool = True,
        delay_range: Sequence[float] = (0.05, 0.18),
        rng: Optional[random.Random] = None,
    ):
        self.keymap = keymap or {}
        self.dry_run = dry_run
        self.humanize = humanize
        self.delay_range = tuple(delay_range)
        self.rng = rng or random.Random()
        self.actions: list[Action] = []  # dry-run 审计轨迹

    def map_key(self, action: str) -> str:
        return self.keymap.get(action, action)

    def sleep(self, seconds: float) -> None:
        if seconds <= 0:
            return
        if self.humanize:
            lo, hi = self.delay_range
            seconds += self.rng.uniform(lo, hi)
        if self.dry_run:
            self.actions.append(Action(time.monotonic(), "sleep", duration=seconds))
            return
        time.sleep(seconds)

    def _send(self, key: str, down: bool) -> None:
        if self.dry_run:
            self.actions.append(
                Action(time.monotonic(), "press" if down else "release", key=key)
            )
            return
        import pydirectinput  # 阶段 1：pip install -r bot/requirements.txt

        if down:
            pydirectinput.keyDown(key)
        else:
            pydirectinput.keyUp(key)

    def tap(self, action: str, duration: float = 0.06) -> None:
        key = self.map_key(action)
        self._send(key, True)
        self.sleep(duration)
        self._send(key, False)

    def hold(self, action: str, seconds: float) -> None:
        key = self.map_key(action)
        self._send(key, True)
        self.sleep(seconds)
        self._send(key, False)

    def move(self, direction: str, seconds: float) -> None:
        """移动原语：按住方向键（left/right）。"""
        self.hold(direction, seconds)
