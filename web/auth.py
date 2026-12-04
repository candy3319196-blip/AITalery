"""Web 控制台: 会话鉴权(hmac 签名 cookie, 无第三方依赖)。"""
from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import time
from pathlib import Path

WEB_DIR = Path(__file__).resolve().parent
CONFIG_PATH = WEB_DIR / "config.json"
DEFAULT_PASSWORD = "admin"  # 首次运行未配置时的默认密码(会告警)

COOKIE_NAME = "ai_maple_session"
SESSION_TTL = 7 * 24 * 3600  # 7 天


def _secret() -> str:
    cfg = {}
    if CONFIG_PATH.exists():
        cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    return cfg.get("secret") or ("dev-secret-change-me")


def get_password() -> str:
    import os
    env = os.environ.get("WEB_PASSWORD")
    if env:
        return env
    if CONFIG_PATH.exists():
        cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        if cfg.get("password"):
            return cfg["password"]
    return DEFAULT_PASSWORD


def hash_password(pw: str) -> str:
    return hashlib.sha256(pw.encode("utf-8")).hexdigest()


def check_password(pw: str) -> bool:
    return secrets.compare_digest(hash_password(pw), hash_password(get_password()))


def sign(data: str) -> str:
    return hmac.new(_secret().encode(), data.encode(), hashlib.sha256).hexdigest()


def make_token() -> str:
    payload = f"{time.time():.0f}|{secrets.token_hex(8)}"
    return f"{payload}.{sign(payload)}"


def verify_token(token: str) -> bool:
    try:
        payload, sig = token.rsplit(".", 1)
        ts = float(payload.split("|")[0])
        if time.time() - ts > SESSION_TTL:
            return False
        return secrets.compare_digest(sig, sign(payload))
    except Exception:
        return False
