@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0.."
set "PYTHONUTF8=1"
echo 执行基础、模拟及独立测试库用例。真实验收另用 python -m scripts.verify
".venv\Scripts\python.exe" -m pytest -q --db || goto fail
echo 已完成
pause
exit /b 0
:fail
echo 操作失败。请检查上方错误、Python 3.11、网络、Docker 状态及 .env 中的端口。
echo 不要删除数据卷，详见 README.md。
pause
exit /b 1
