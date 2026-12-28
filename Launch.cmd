@echo off
setlocal
cd /d "%~dp0"
set "ENGINE="
where ollama >nul 2>&1
if not errorlevel 1 set "ENGINE=--ollama qwen3:0.6b"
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
