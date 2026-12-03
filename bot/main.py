"""机器人主入口（半自动单趟模式）。

用法：
  python bot/main.py                    # dry-run：扫描 inbox 并执行第一个任务
  python bot/main.py --live             # 真实模式（需先 pip install -r bot/requirements.txt）
  python bot/main.py --task <文件>      # 直接执行指定任务脚本（不经过 inbox）

流程：加载配置 → 建安全/键鼠/执行器 → 拾取任务 → 执行 → 完成移入 inbox/done/ → 写 status.json
"""
from __future__ import annotations

import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # Windows 控制台中文不乱码
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from bot.config import load  # noqa: E402
from bot.control.keys import KeyController  # noqa: E402
from bot.planner.executor import Executor  # noqa: E402
from bot.planner.predicates import DictScope  # noqa: E402
from bot.safety.guard import Guard  # noqa: E402


def pick_task(inbox: Path):
    if not inbox.exists():
        return None
    cmds = sorted(inbox.glob("cmd-*.json"))
    return cmds[0] if cmds else None


def build_state() -> dict:
    state = {
        "hp": 1.0, "mp": 1.0, "map": "训练场I", "pos": (0, 0),
        "buffs": set(), "items": {}, "_mobs_visible": set(), "_kills": 0,
    }
    state["buff_active"] = lambda skill: skill in state["buffs"]
    state["item_count"] = lambda item: int(state["items"].get(item, 0))
    state["mob_visible"] = lambda mob: mob in state["_mobs_visible"]
    return state


def write_status(root: Path, status: dict) -> None:
    path = root / "logs" / "status.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(status, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> int:
    args = sys.argv[1:]
    live = "--live" in args
    task_arg = None
    if "--task" in args:
        i = args.index("--task")
        if i + 1 >= len(args):
            print("[bot] --task 需要一个文件参数")
            return 2
        task_arg = Path(args[i + 1])

    cfg = load()
    dry_run = (not live) and cfg.dry_run
    root = ROOT
    inbox = root / cfg.inbox_dir
    logs_dir = root / cfg.logs_dir
    logs_dir.mkdir(parents=True, exist_ok=True)

    keys = KeyController(
        keymap=cfg.keys, dry_run=dry_run, humanize=cfg.humanize,
        delay_range=tuple(cfg.delay_range),
    )
    guard = Guard(stop_file=inbox / "STOP", alert_dir=logs_dir)
    executor = Executor(
        guard=guard, keys=keys, scope=DictScope(build_state()),
        logs_dir=logs_dir, dry_run=dry_run,
    )

    if task_arg is not None:
        task_path, label = task_arg, str(task_arg)
    else:
        picked = pick_task(inbox)
        if picked is None:
            print("[bot] inbox 为空，无事可做（半自动：AI 把 cmd-*.json 写入 inbox）")
            write_status(root, {
                "ts": datetime.now(timezone.utc).isoformat(),
                "phase": "skeleton-dryrun",
                "mode": "live" if live else "dry-run",
                "game_connected": False,
                "last_task": None,
                "last_error": None,
            })
            return 0
        task_path, label = picked, picked.name

    try:
        task = json.loads(task_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        print(f"[bot] 任务文件读取失败: {task_path} -> {e}")
        return 2

    print(f"[bot] mode={'live' if live else 'dry-run'} task={label} id={task.get('id', '?')}")
    report = executor.run_task(task)
    steps = ", ".join(s.status for s in report.steps) or "-"
    print(f"[bot] result={report.status} steps=[{steps}] alerts={len(report.alerts)}")
    for a in report.alerts:
        print(f"[bot] ALERT: {a}")

    if report.status == "completed" and task_arg is None:
        done = inbox / "done"
        done.mkdir(exist_ok=True)
        target = done / f"{task_path.stem}.done.json"
        shutil.move(str(task_path), str(target))
        print(f"[bot] 任务已归档: {target}")

    write_status(root, {
        "ts": datetime.now(timezone.utc).isoformat(),
        "phase": "skeleton-dryrun",
        "mode": "live" if live else "dry-run",
        "game_connected": False,
        "last_task": report.as_dict(),
        "last_error": None,
    })
    return 0 if report.status == "completed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
