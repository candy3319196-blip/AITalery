"""任务执行器：把 inbox 任务 JSON 逐步执行，写 JSONL 日志，失败即告警停下（半自动）。

骨架说明（阶段 1 起逐步替换为真实实现）：
- 各 op 目前是 dry-run 语义（记录动作、推进状态机）；
- timeout 由 handler 自行检查（kill 等循环原语）；抢占式中断阶段 1 引入监控线程；
- 未实现的 op（move/talk/dungeon 等）立即失败，按 on_fail 处置。
"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path


class StepFailed(Exception):
    """步骤失败（可重试）。"""


class NotImplementedOp(Exception):
    """op 尚未实现（不重试）。"""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _file_ts() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S") + f"{time.monotonic_ns() % 1000000:06d}"


def _ms(t0: float) -> int:
    return int((time.monotonic() - t0) * 1000)


@dataclass
class StepResult:
    index: int
    op: str
    status: str  # ok | skipped | failed
    detail: str = ""
    duration_ms: int = 0

    def as_dict(self) -> dict:
        return {
            "index": self.index,
            "op": self.op,
            "status": self.status,
            "detail": self.detail,
            "duration_ms": self.duration_ms,
        }


@dataclass
class RunReport:
    task_id: str
    name: str = ""
    status: str = "completed"  # completed | stopped
    steps: list = field(default_factory=list)
    alerts: list = field(default_factory=list)

    def as_dict(self) -> dict:
        return {
            "task_id": self.task_id,
            "name": self.name,
            "status": self.status,
            "steps": [s.as_dict() for s in self.steps],
            "alerts": self.alerts,
        }


class Executor:
    def __init__(self, guard, keys, scope, logs_dir, dry_run=True,
                 default_timeout=60.0, time_scale=1.0):
        self.guard = guard
        self.keys = keys
        self.scope = scope
        self.logs_dir = Path(logs_dir)
        self.dry_run = dry_run
        self.default_timeout = default_timeout
        self.time_scale = time_scale
        self._handlers = {
            "check": self._op_check,
            "wait": self._op_wait,
            "rest": self._op_wait,
            "use": self._op_use,
            "buff": self._op_buff,
            "kill": self._op_kill,
        }

    # ---------- 生命周期 ----------

    def run_task(self, task: dict) -> RunReport:
        report = RunReport(task.get("id", "?"), task.get("name", ""))
        data = getattr(self.scope, "data", None)
        if isinstance(data, dict):
            data["_kills"] = 0  # 每个任务独立计数
        log_path = self.logs_dir / f"run-{_file_ts()}-{report.task_id}.jsonl"
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        with log_path.open("a", encoding="utf-8") as logf:
            for index, step in enumerate(task.get("steps", [])):
                if not self.guard.check():
                    report.status = "stopped"
                    report.alerts.append(self.guard.reason)
                    break
                result = self._run_step(step, index)
                report.steps.append(result)
                logf.write(
                    json.dumps(
                        {"ts": _now(), "task_id": report.task_id, **result.as_dict()},
                        ensure_ascii=False,
                    )
                    + "\n"
                )
                if result.status == "failed":
                    on_fail = step.get("on_fail", "stop")
                    if on_fail == "skip":
                        continue
                    # stop 与 goto_step（占位，阶段 3 实现）都按半自动形态停下
                    reason = (
                        f"task={report.task_id} step={index} op={result.op} "
                        f"failed: {result.detail} (on_fail={on_fail})"
                    )
                    self.guard.trip(reason)
                    report.status = "stopped"
                    report.alerts.append(reason)
                    break
        return report

    def _run_step(self, step: dict, index: int) -> StepResult:
        op = step.get("op", "")
        t0 = time.monotonic()
        when = step.get("when")
        if when:
            from bot.planner.predicates import ExprError, eval_expr, parse_expr

            try:
                if not eval_expr(parse_expr(when), self.scope):
                    return StepResult(index, op, "skipped", f"when false: {when}", _ms(t0))
            except ExprError as e:
                return StepResult(index, op, "failed", f"when 表达式错误: {e}", _ms(t0))
        handler = self._handlers.get(op)
        if handler is None:
            return StepResult(index, op, "failed", f"op 未实现: {op}", _ms(t0))
        attempts = 1 + int(step.get("retry", 2))
        last: StepFailed | None = None
        for attempt in range(attempts):
            if not self.guard.check():
                return StepResult(index, op, "failed", f"guard stop: {self.guard.reason}", _ms(t0))
            try:
                handler(step)
                return StepResult(index, op, "ok", f"attempt={attempt + 1}", _ms(t0))
            except StepFailed as e:
                last = e
        return StepResult(index, op, "failed", str(last), _ms(t0))

    # ---------- op 实现（dry-run 语义） ----------

    def _state(self) -> dict:
        data = getattr(self.scope, "data", None)
        return data if isinstance(data, dict) else {}

    def _op_check(self, step: dict) -> None:
        cond = step.get("condition")
        if not cond:
            return
        from bot.planner.predicates import ExprError, eval_expr, parse_expr

        try:
            ok = eval_expr(parse_expr(cond), self.scope)
        except ExprError as e:
            raise StepFailed(f"condition 表达式错误: {e}")
        if not ok:
            raise StepFailed(f"check 未满足: {cond}")

    def _op_wait(self, step: dict) -> None:
        seconds = float(step.get("seconds", 0))
        timeout = float(step.get("timeout", self.default_timeout))
        self.keys.sleep(min(seconds, timeout) * self.time_scale)

    def _op_use(self, step: dict) -> None:
        item = step.get("item", "?")
        self.keys.tap("use")
        state = self._state()
        state["hp"] = 1.0  # 模拟吃药回满（阶段 1 改为感知驱动）
        state["mp"] = 1.0

    def _op_buff(self, step: dict) -> None:
        skill = step.get("skill", "?")
        self.keys.tap("buff")
        self._state().setdefault("buffs", set()).add(skill)

    def _op_kill(self, step: dict) -> None:
        mob = step.get("mob", "?")
        target = int(step.get("count", 1))
        timeout = float(step.get("timeout", self.default_timeout))
        state = self._state()
        killed = int(state.get("_kills", 0))
        t0 = time.monotonic_ns()
        while killed < target:
            if not self.guard.check():
                raise StepFailed(f"guard stop: {self.guard.reason}")
            if time.monotonic_ns() - t0 >= timeout * 1e9:
                raise StepFailed(f"kill {mob} 超时: 已杀 {killed}/{target}")
            self.keys.tap("attack")
            killed += 1
            state["_kills"] = killed
        state["_kills"] = 0
