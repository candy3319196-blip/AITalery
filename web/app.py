"""Web 控制台 v1: 登录 / 任务安排(inbox) / 状态 / 日志

启动: py -m web.app  (默认 0.0.0.0:8800)
说明: 控制台只是 UI 层, 复用 inbox 任务 DSL 与 logs/status.json, 不做业务逻辑。
"""
from __future__ import annotations

import json
import time
from pathlib import Path

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from starlette.responses import Response

from web import auth

ROOT = Path(__file__).resolve().parent.parent
INBOX = ROOT / "inbox"
DONE = INBOX / "done"
LOGS = ROOT / "logs"
STATUS_FILE = LOGS / "status.json"

app = FastAPI(title="AI MapleStory 控制台")
templates = Jinja2Templates(directory=str(Path(__file__).resolve().parent / "templates"))

TASK_TYPES = ["kill", "collect", "quest-chain", "boss", "custom"]


def current_user(request: Request) -> str | None:
    token = request.cookies.get(auth.COOKIE_NAME)
    return "admin" if token and auth.verify_token(token) else None


def require_login(request: Request):
    return current_user(request) is None


def render(request: Request, name: str, **ctx) -> HTMLResponse:
    return templates.TemplateResponse(request, name, {"user": current_user(request), **ctx})


# ---------- 登录 ----------
@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    if not require_login(request):
        return RedirectResponse("/tasks", status_code=302)
    return render(request, "login.html", error=None)


@app.post("/login")
def login(request: Request, password: str = Form(...)):
    if not auth.check_password(password):
        return render(request, "login.html", error="密码错误")
    resp = RedirectResponse("/tasks", status_code=302)
    resp.set_cookie(auth.COOKIE_NAME, auth.make_token(), httponly=True, samesite="lax")
    return resp


@app.get("/logout")
def logout():
    resp = RedirectResponse("/login", status_code=302)
    resp.delete_cookie(auth.COOKIE_NAME)
    return resp


# ---------- 任务 ----------
def list_tasks():
    pending, done = [], []
    for p in sorted(INBOX.glob("*.json"), reverse=True):
        try:
            pending.append({"name": p.stem, "data": json.loads(p.read_text(encoding="utf-8"))})
        except Exception:
            continue
    for p in sorted(DONE.glob("*.done.json"), reverse=True)[:50]:
        try:
            done.append({"name": p.stem, "data": json.loads(p.read_text(encoding="utf-8"))})
        except Exception:
            continue
    return pending, done


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    return RedirectResponse("/tasks" if not require_login(request) else "/login", status_code=302)


@app.get("/tasks", response_class=HTMLResponse)
def tasks_page(request: Request):
    if require_login(request):
        return RedirectResponse("/login", status_code=302)
    pending, done = list_tasks()
    return render(request, "tasks.html", pending=pending, done=done,
                  task_types=TASK_TYPES, error=None)


@app.post("/tasks")
def create_task(request: Request, name: str = Form(...), task_type: str = Form(...),
                params_json: str = Form("")):
    if require_login(request):
        return RedirectResponse("/login", status_code=302)
    error = None
    try:
        params = json.loads(params_json) if params_json.strip() else {}
        task = {"type": task_type, "name": name, "params": params, "created_by": "web",
                "created_at": time.strftime("%Y-%m-%d %H:%M:%S")}
        ts = time.strftime("%Y%m%d-%H%M%S")
        (INBOX / f"{ts}-{name}.json").write_text(
            json.dumps(task, ensure_ascii=False, indent=2), encoding="utf-8")
    except json.JSONDecodeError:
        error = "参数必须是合法 JSON"
    pending, done = list_tasks()
    return render(request, "tasks.html", pending=pending, done=done,
                  task_types=TASK_TYPES, error=error)


@app.post("/tasks/{name}/cancel")
def cancel_task(name: str):
    src = INBOX / f"{name}.json"
    if src.exists():
        src.rename(DONE / f"{name}.cancelled.json")
    return RedirectResponse("/tasks", status_code=302)


# ---------- 状态 ----------
@app.get("/status", response_class=HTMLResponse)
def status_page(request: Request):
    if require_login(request):
        return RedirectResponse("/login", status_code=302)
    status = {}
    if STATUS_FILE.exists():
        try:
            status = json.loads(STATUS_FILE.read_text(encoding="utf-8"))
        except Exception:
            status = {"error": "status.json 解析失败"}
    db_stats = {}
    try:
        import sqlite3
        db = sqlite3.connect(str(ROOT / "wz_data" / "maple.sqlite"))
        db_stats = {
            "地图": db.execute("SELECT COUNT(*) FROM maps").fetchone()[0],
            "怪物": db.execute("SELECT COUNT(*) FROM mobs").fetchone()[0],
            "平台": db.execute("SELECT COUNT(*) FROM footholds").fetchone()[0],
            "跨图边": db.execute("SELECT COUNT(*) FROM map_edges").fetchone()[0],
            "刷怪点": db.execute("SELECT COUNT(*) FROM life").fetchone()[0],
        }
        db.close()
    except Exception as e:
        db_stats = {"错误": str(e)}
    return render(request, "status.html", status=status, db_stats=db_stats)


# ---------- 日志 ----------
@app.get("/logs", response_class=HTMLResponse)
def logs_page(request: Request):
    if require_login(request):
        return RedirectResponse("/login", status_code=302)
    log_files = sorted(LOGS.glob("*.jsonl"), reverse=True)
    lines = []
    if log_files:
        lines = log_files[0].read_text(encoding="utf-8", errors="replace").strip().splitlines()[-80:]
    return render(request, "logs.html", lines=lines, log_file=log_files[0].name if log_files else None)


# ---------- 健康检查 ----------
@app.get("/healthz")
def healthz():
    return {"ok": True, "ts": time.time()}


def main():
    import uvicorn
    print(f"默认密码: {auth.get_password()}" + ("  (警告: 用的是默认密码, 请修改 web/config.json!)"
          if auth.get_password() == auth.DEFAULT_PASSWORD else ""))
    uvicorn.run(app, host="0.0.0.0", port=8800)


if __name__ == "__main__":
    main()
