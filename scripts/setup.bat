@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0.."
set "PYTHONUTF8=1"
echo [1/3] 检查 Python 3.11 并建立本地虚拟环境
if exist ".venv\Scripts\python.exe" goto ready
py -3.11 -m venv .venv 2>nul && goto ready
python -c "import sys;assert sys.version_info[:2]==(3,11)" || goto fail
python -m venv .venv || goto fail
:ready
".venv\Scripts\python.exe" -c "import sys;assert sys.version_info[:2]==(3,11)" || goto fail
echo [2/3] 安装基础依赖。模型请另运行 model.bat
".venv\Scripts\python.exe" -m pip install -r requirements-core.txt || goto fail
".venv\Scripts\python.exe" -m backend.config || goto fail
echo [3/3] 启动 Docker 并初始化主库和独立测试库
docker compose up -d --wait || goto fail
".venv\Scripts\python.exe" -m backend.db.init || goto fail
".venv\Scripts\python.exe" -m backend.db.init --test --seed || goto fail
".venv\Scripts\python.exe" -m backend.db.init --check || goto fail
".venv\Scripts\python.exe" -m scripts.folders || goto fail
echo 基础环境已就绪，可运行 test.bat 或 start.bat
echo 已完成
pause
exit /b 0
:fail
echo 操作失败。请检查上方错误、Python 3.11、网络、Docker 状态及 .env 中的端口。
echo 不要删除数据卷，详见 README.md。
pause
exit /b 1
