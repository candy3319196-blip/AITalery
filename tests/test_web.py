"""Web 控制台冒烟测试: 登录鉴权/任务下发/状态页。"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # 项目根入 sys.path

from fastapi.testclient import TestClient

from web.app import app, INBOX


class TestWebConsole(unittest.TestCase):
    def setUp(self):
        self.c = TestClient(app)

    def test_healthz(self):
        r = self.c.get("/healthz")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()["ok"])

    def test_tasks_requires_login(self):
        r = self.c.get("/tasks", follow_redirects=False)
        self.assertIn(r.status_code, (302, 307))
        self.assertIn("login", r.headers.get("location", ""))

    def test_wrong_password_rejected(self):
        r = self.c.post("/login", data={"password": "definitely-wrong"})
        self.assertEqual(r.status_code, 200)
        self.assertIn("密码错误", r.text)

    def test_login_and_create_task(self):
        r = self.c.post("/login", data={"password": "admin"}, follow_redirects=False)
        self.assertEqual(r.status_code, 302)
        r = self.c.post("/tasks", data={
            "name": "web-smoke-test", "task_type": "kill",
            "params_json": '{"map": 104040000, "mob": "Pig", "count": 5}'})
        self.assertEqual(r.status_code, 200)
        files = list(INBOX.glob("*web-smoke-test.json"))
        self.assertTrue(files, "任务应写入 inbox")
        self.assertIn("web-smoke-test", r.text)
        for f in files:
            f.unlink()  # 清理

    def test_status_page_after_login(self):
        self.c.post("/login", data={"password": "admin"})
        r = self.c.get("/status")
        self.assertEqual(r.status_code, 200)
        self.assertIn("知识库", r.text)

    def test_logs_page(self):
        self.c.post("/login", data={"password": "admin"})
        r = self.c.get("/logs")
        self.assertEqual(r.status_code, 200)


if __name__ == "__main__":
    unittest.main()
