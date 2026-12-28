@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" run.py --open
) else (
  where py >nul 2>&1
  if errorlevel 1 (
    python run.py --open
  ) else (
    py -3 run.py --open
  )
)
if errorlevel 1 pause
