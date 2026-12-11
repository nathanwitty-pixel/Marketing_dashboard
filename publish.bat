@echo off
REM Double-click to publish the dashboard: runs every check, shows what changed, then asks before it
REM commits and pushes to GitHub (Streamlit Cloud redeploys from main). Nothing is pushed unless
REM every check passes and you answer y.   Checks only:  publish.bat --dry-run
cd /d "%~dp0"
REM The project's Python: DASHBOARD_PYTHON if set, else the "denri" conda env in this user's home, else python on PATH.
set "PY=%DASHBOARD_PYTHON%"
if "%PY%"=="" if exist "%USERPROFILE%\.conda\envs\denri\python.exe" set "PY=%USERPROFILE%\.conda\envs\denri\python.exe"
if "%PY%"=="" set "PY=python"
"%PY%" scripts\publish.py %*
pause
