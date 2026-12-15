@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0.."
set "PYTHONUTF8=1"
echo 首次安装 CPU 推理依赖并下载模型。如已离线安装请直接运行 python -m scripts.model
".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto fail
".venv\Scripts\python.exe" -m pip check || goto fail
".venv\Scripts\python.exe" -m scripts.model || goto fail
echo 已完成
pause
exit /b 0
:fail
echo 操作失败。请检查上方错误、Python 3.11、网络、Docker 状态及 .env 中的端口。
echo 不要删除数据卷，详见 README.md。
pause
exit /b 1
