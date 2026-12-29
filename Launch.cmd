@echo off
setlocal
cd /d "%~dp0"
set "ENGINE=--ollama auto"
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" run.py --open %ENGINE%
) else (
  where py >nul 2>&1
  if errorlevel 1 (
    python run.py --open %ENGINE%
  ) else (
    py -3 run.py --open %ENGINE%
  )
)
if errorlevel 1 pause
