"""Private loopback API for the native client. The parent owns the lifetime."""
import base64
import io
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import threading
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.chdir(HERE)

def watch(fd):
    # Pipe EOF also covers an unexpected exit of the desktop client.
    os.read(fd, 1)
    os._exit(0)

def say(msg):
    print(msg, flush=True)

def command(args, timeout):
    try:
        return subprocess.run(["docker", *args], stdin=subprocess.DEVNULL,
               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=timeout,
               creationflags=subprocess.CREATE_NO_WINDOW).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False

def ready():
    from backend.db.connection import connect
    try:
        with connect() as conn:
            return conn.execute("SELECT (SELECT count(*) FROM information_schema.tables WHERE table_schema='public' AND table_name IN ('categories','tags','documents','document_tags','document_chunks','search_history'))=6 "
                                "AND EXISTS (SELECT FROM pg_extension WHERE extname='vector')").fetchone()[0]
    except Exception:
        return False

def boot():
    from dotenv import dotenv_values
    token = sys.stdin.buffer.readline().strip().decode("ascii")
    raw = base64.b64decode(sys.stdin.buffer.readline()).decode("utf-8-sig")
    assert len(token) >= 32
    # Keep the lifetime signal separate from libraries that inspect stdin.
    pipe = os.dup(0)
    with open(os.devnull, "rb") as empty:
        os.dup2(empty.fileno(), 0)
    threading.Thread(target=watch, args=(pipe,), daemon=True).start()
    password = dotenv_values(stream=io.StringIO(raw), interpolate=False)["DB_PASSWORD"]
    os.environ.update(DB_PASSWORD=password, DB_NAME="docsearch", DB_USER="docsearch",
                      DB_HOST="127.0.0.1", DB_PORT="55437", COMPOSE_PROJECT_NAME="docsearch_desktop_21")
    os.environ.update(MODEL_DIR=str(HERE/"model"), MODEL_OFFLINE="1", HF_HUB_OFFLINE="1",
                      HF_HUB_DISABLE_TELEMETRY="1", TOKENIZERS_PARALLELISM="false")
    test = "--test" in sys.argv
    os.environ.update(DOCSEARCH_TEST="1" if test else "0", TEST_DB_NAME="docsearch_desktop_test")
    say("正在连接本地文档库…")
    if not ready():
        if not command(["info"], 8):
            say("正在启动 Docker Desktop，首次启动可能需要一两分钟…")
            command(["desktop","start","--detach"], 25)
            for _ in range(60):
                if command(["info"], 5): break
                time.sleep(1)
            else:
                say("!Docker Desktop 未就绪，请打开它并等待引擎运行后重试。")
                return
        say("正在准备独立数据库…首次下载镜像需要联网，请稍候。")
        if not command(["compose", "-f", "compose.yaml", "up", "-d", "--no-recreate", "--wait", "db"], 900):
            say("!数据库启动失败。请检查 Docker 镜像下载、Linux 容器模式和端口 55437。")
            return
        say("正在初始化文档表和向量扩展…")
        from backend.db.connection import connect
        if test:
            from backend.db.init import init_test
            init_test()
        with connect() as conn:
            conn.execute((HERE / "backend/db/schema.sql").read_text(encoding="utf8"))
        if not ready():
            say("!文档库未就绪，请检查 Docker 数据卷与当前用户的配置。")
            return
    say("正在加载文档服务…")
    import uvicorn
    from backend.main import app
    from fastapi.responses import Response
    @app.middleware("http")
    async def guard(req, call_next):
        if not secrets.compare_digest(req.headers.get("authorization","").encode(), ("Bearer "+token).encode()):
            return Response(status_code=403)
        return await call_next(req)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        sock.listen()
        say("PORT "+str(sock.getsockname()[1]))
        cfg = uvicorn.Config(app, log_level="error", access_log=False, proxy_headers=False)
        uvicorn.Server(cfg).run(sockets=[sock])

if __name__ == "__main__":
    try:
        boot()
    except Exception as exc:
        say("!启动失败（"+type(exc).__name__+"），请检查应用文件是否完整。")
        sys.exit(1)
