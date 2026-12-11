@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul
set PYTHONUTF8=1
if not exist ".venv\Scripts\python.exe" (
  py -3.13 -m venv .venv || py -3 -m venv .venv || goto failed
)
if not exist ".venv\submitguard-ready" (
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto failed
  echo ready>".venv\submitguard-ready"
)
if not exist "frontend\dist\index.html" (
  pushd frontend
  call npm ci || goto failed
  call npm run build || goto failed
  popd
)
echo SubmitGuard    http://127.0.0.1:8765/
set SG_PUBLIC=0
".venv\Scripts\python.exe" -m uvicorn backend.api:app --host 127.0.0.1 --port 8765
exit /b %errorlevel%
:failed
echo Setup failed. Check Python 3.11+, Node.js 22.12+ and the network.
pause
exit /b 1
