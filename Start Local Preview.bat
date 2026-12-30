@echo off
cd /d "%~dp0"
where py >nul 2>&1
if %errorlevel%==0 (
  py -3 scripts\preview.py
) else (
  python scripts\preview.py
)
pause
