"""安全层：急停检查与告警（半自动形态：异常即停下等人工）。

当前已实现：STOP 文件急停 + 告警文件。
阶段 1 补充：热键急停监听线程、兜底保护（HP 阈值撤退、卡死检测）。
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path


class Guard:
    def __init__(self, stop_file: Path, alert_dir: Path):
        self.stop_file = Path(stop_file)
        self.alert_dir = Path(alert_dir)
        self.tripped = False
        self.reason = ""

    def check(self) -> bool:
        """每个动作/步骤前调用；False 表示应停止。"""
        if self.tripped:
            return False
        if self.stop_file.exists():
            self._trip(f"STOP file detected: {self.stop_file.name}")
            return False
        return True

    def trip(self, reason: str) -> None:
        self._trip(reason)

    def _trip(self, reason: str) -> None:
        if self.tripped:
            return
        self.tripped = True
        self.reason = reason
        self.alert_dir.mkdir(parents=True, exist_ok=True)
        now = datetime.now(timezone.utc)
        name = now.strftime("alert-%Y%m%dT%H%M%SZ.json")
        alert = {
            "ts": now.isoformat(),
            "reason": reason,
            "action": "halt_and_wait",
        }
        (self.alert_dir / name).write_text(
            json.dumps(alert, ensure_ascii=False, indent=2), encoding="utf-8"
        )
