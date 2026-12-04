import urllib.request

base = "http://127.0.0.1:8800"
with urllib.request.urlopen(base + "/healthz", timeout=15) as r:
    print("healthz:", r.status, r.read().decode())
with urllib.request.urlopen(base + "/login", timeout=15) as r:
    print("login page:", r.status, "含登录表单:", "登 录" in r.read().decode("utf-8", "replace"))
with urllib.request.urlopen(base + "/tasks", timeout=15) as r:
    print("tasks(未登录):", r.status, "-> 跳转:", r.url)
