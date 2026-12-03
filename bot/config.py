"""配置加载。

优先级：bot/config.json（用户配置）> bot/config.example.json（默认）。
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = ROOT / "bot" / "config.example.json"
USER_CONFIG = ROOT / "bot" / "config.json"


@dataclass
class Config:
    game_window_title: str = ""          # 游戏窗口标题（阶段 0 填写）
    window_mode: str = "windowed"        # 窗口模式（强烈建议）
    capture_fps: int = 10                # 截屏帧率
    screen_region: list = field(default_factory=list)  # 截屏区域 [x,y,w,h]，空 = 自动
    keys: dict = field(default_factory=dict)  # 动作 -> 按键名，阶段 0 按角色按键表填写
    dry_run: bool = True                 # 默认 dry-run；--live 或改 false 进入真实输入
    humanize: bool = True                # 拟人化随机延迟
    delay_range: list = field(default_factory=lambda: [0.05, 0.18])
    inbox_dir: str = "inbox"
    logs_dir: str = "logs"
    status_file: str = "logs/status.json"
    safety: dict = field(
        default_factory=lambda: {
            "hotkey_stop": "F12",   # 一键急停热键（最高优先级功能）
            "auto_heal_hp": 60,     # HP 低于 60% 自动吃药
            "auto_heal_mp": 20,     # MP 低于 20% 自动吃蓝
        }
    )
    source: str = ""                    # 实际加载的配置文件路径


def load(path: Path | None = None) -> Config:
    src: Path = path or (USER_CONFIG if USER_CONFIG.exists() else DEFAULT_CONFIG)
    data = json.loads(src.read_text(encoding="utf-8"))
    cfg = Config(**{k: v for k, v in data.items() if k in Config.__dataclass_fields__})
    cfg.source = str(src)
    return cfg
