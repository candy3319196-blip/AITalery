import tempfile
import unittest
from pathlib import Path

from bot.control.keys import KeyController
from bot.planner.executor import Executor
from bot.planner.predicates import DictScope
from bot.safety.guard import Guard


def make_env(tmp: Path):
    guard = Guard(stop_file=tmp / "inbox" / "STOP", alert_dir=tmp / "logs")
    keys = KeyController(dry_run=True, humanize=False, delay_range=(0.0, 0.0))
    state = {
        "hp": 1.0, "mp": 1.0, "map": "训练场I", "pos": (0, 0),
        "buffs": set(), "items": {"红色药水": 3}, "_mobs_visible": set(), "_kills": 0,
    }
    state["buff_active"] = lambda s: s in state["buffs"]
    state["item_count"] = lambda i: int(state["items"].get(i, 0))
    state["mob_visible"] = lambda m: m in state["_mobs_visible"]
    executor = Executor(
        guard=guard, keys=keys, scope=DictScope(state),
        logs_dir=tmp / "logs", dry_run=True, time_scale=0.0,
    )
    return guard, keys, state, executor


class TestExecutor(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="msbot_test_"))
        self.guard, self.keys, self.state, self.executor = make_env(self.tmp)

    def test_task_completes(self):
        task = {"id": "t1", "name": "冒烟", "steps": [
            {"op": "check", "condition": "map == '训练场I'"},
            {"op": "buff", "skill": "圣甲术", "when": "not buff_active('圣甲术')"},
            {"op": "kill", "mob": "绿水灵", "count": 3, "timeout": 30, "retry": 1},
            {"op": "use", "item": "红色药水", "when": "hp < 60%"},
            {"op": "rest", "seconds": 2},
        ]}
        rep = self.executor.run_task(task)
        self.assertEqual(rep.status, "completed")
        self.assertEqual([s.status for s in rep.steps], ["ok", "ok", "ok", "skipped", "ok"])
        self.assertEqual(self.state["_kills"], 0)  # kill 完成计数已重置
        self.assertEqual(self.state["buffs"], {"圣甲术"})
        self.assertTrue(any(f.name.startswith("run-") for f in (self.tmp / "logs").glob("*.jsonl")))

    def test_unimplemented_op_stops_with_alert(self):
        task = {"id": "t2", "steps": [{"op": "dungeon", "script": "x"}]}
        rep = self.executor.run_task(task)
        self.assertEqual(rep.status, "stopped")
        self.assertTrue(rep.alerts)
        self.assertTrue(any(f.name.startswith("alert-") for f in (self.tmp / "logs").glob("*.json")))

    def test_on_fail_skip(self):
        task = {"id": "t3", "steps": [
            {"op": "talk", "option": "x", "on_fail": "skip"},
            {"op": "wait", "seconds": 1},
        ]}
        rep = self.executor.run_task(task)
        self.assertEqual(rep.status, "completed")
        self.assertEqual([s.status for s in rep.steps], ["failed", "ok"])

    def test_stop_file_halts(self):
        (self.tmp / "inbox").mkdir()
        (self.tmp / "inbox" / "STOP").write_text("", encoding="utf-8")
        task = {"id": "t4", "steps": [{"op": "wait", "seconds": 1}]}
        rep = self.executor.run_task(task)
        self.assertEqual(rep.status, "stopped")
        self.assertEqual(rep.steps, [])

    def test_kill_timeout(self):
        task = {"id": "t5", "steps": [
            {"op": "kill", "mob": "绿水灵", "count": 100, "timeout": 0, "retry": 0},
        ]}
        rep = self.executor.run_task(task)
        self.assertEqual(rep.status, "stopped")
        self.assertIn("超时", rep.steps[0].detail)

    def test_check_fail_retry(self):
        task = {"id": "t6", "steps": [
            {"op": "check", "condition": "map == '不存在的地图'", "retry": 1},
        ]}
        rep = self.executor.run_task(task)
        self.assertEqual(rep.status, "stopped")
        self.assertEqual(rep.steps[0].status, "failed")
        self.assertIn("check 未满足", rep.steps[0].detail)


if __name__ == "__main__":
    unittest.main()
