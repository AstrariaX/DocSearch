@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0.."
set "PYTHONUTF8=1"
echo 请填写角色和提交阶段
".venv\Scripts\python.exe" scripts\package.py || goto fail
echo 已完成
pause
exit /b 0
:fail
echo 操作失败。请检查上方错误、Python 3.11、网络、Docker 状态及 .env 中的端口。
echo 不要删除数据卷，详见 README.md。
pause
exit /b 1
