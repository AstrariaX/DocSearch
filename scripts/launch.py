"""在 Compose 就绪后启动两个独立子进程，退出只清理本次启动的应用。"""
import os
import socket
import subprocess
import sys
import time
import httpx


def main():
    api = int(os.getenv("API_PORT", "8000"))
    ui = int(os.getenv("UI_PORT", "8501"))
    if api == ui:
        raise SystemExit("API_PORT 与 UI_PORT 不能相同")
    for port in (api, ui):
        try:
            with socket.socket() as s:
                s.bind(("127.0.0.1", port))
        except OSError:
            raise SystemExit(f"端口 {port} 被占用，请调整 API_PORT 或 UI_PORT")
    base = f"http://127.0.0.1:{api}"
    check = "--check" in sys.argv
    processes = []
    try:
        backend = subprocess.Popen([sys.executable, "-m", "uvicorn", "backend.main:app",
                                    "--host", "127.0.0.1", "--port", str(api)])
        processes.append(backend)
        for _ in range(60):
            if backend.poll() is not None:
                raise SystemExit("API 启动失败，请查看上方日志")
            try:
                r = httpx.get(base + "/api/health", trust_env=False, timeout=6)
                if r.status_code == 200 and not r.json()["data"]["mock"]:
                    break
                raise SystemExit("后端未就绪，请检查 PostgreSQL 和 pgvector")
            except httpx.ConnectError:
                time.sleep(0.5)
        else:
            raise SystemExit("后端启动超时")
        env = {k: v for k, v in os.environ.items() if not k.startswith(("DB_", "TEST_DB_", "PG"))}
        env["DOCSEARCH_API_URL"] = base
        print(f"接口文档 {base}/docs · 网页 http://127.0.0.1:{ui} · Ctrl+C 停止")
        if check:
            env["STREAMLIT_SERVER_HEADLESS"] = "true"
        processes.append(subprocess.Popen([sys.executable, "-m", "streamlit", "run", "frontend/app.py",
            "--server.address", "127.0.0.1", "--server.port", str(ui),
            "--browser.gatherUsageStats", "false"], env=env))
        if check:
            from frontend.api_client import request
            os.environ["DOCSEARCH_API_URL"] = base
            print("API", request("GET", "health"))
            print("分类数", len(request("GET", "categories")))
            with httpx.Client(trust_env=False) as client:
                for path in ["/docs", "/openapi.json"]:
                    print(path, client.get(base + path).raise_for_status().status_code)
                for _ in range(60):
                    try:
                        response = client.get(f"http://127.0.0.1:{ui}/_stcore/health")
                        if response.text == "ok" and processes[1].poll() is None:
                            print("Streamlit ok")
                            return
                    except httpx.ConnectError:
                        pass
                    time.sleep(0.5)
            raise SystemExit("前端未就绪")
        while all(p.poll() is None for p in processes):
            time.sleep(0.4)
        if any(p.poll() not in (0, None) for p in processes):
            raise SystemExit("应用异常退出")
    except KeyboardInterrupt:
        pass
    finally:
        for p in reversed(processes):
            if p.poll() is None:
                p.terminate()
            p.wait(timeout=10)


if __name__ == "__main__":
    main()
