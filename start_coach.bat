@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\garmin-web.exe" (
    ".venv\Scripts\garmin-web.exe" --host 127.0.0.1 --port 8080
) else (
    garmin-web --host 127.0.0.1 --port 8080
)
endlocal
