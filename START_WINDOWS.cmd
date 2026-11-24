@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto dependencies
where py >nul 2>nul
if errorlevel 1 goto try_python
py -3 -m venv .venv
if errorlevel 1 goto failed
goto dependencies
:try_python
where python >nul 2>nul
if errorlevel 1 goto no_python
python -m venv .venv
if errorlevel 1 goto failed
:dependencies
".venv\Scripts\python.exe" -c "import flask, tzdata; from importlib.metadata import version; assert version('Flask') == '3.1.2'" >nul 2>nul
if not errorlevel 1 goto run
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed
:run
echo.
echo Open http://127.0.0.1:5000 in your browser once the server starts.
echo Keep this window open throughout the demonstration.
echo.
".venv\Scripts\python.exe" run.py
pause
exit /b
:no_python
echo Python 3.10 or newer is required. Install Python, then run this file again.
pause
exit /b 1
:failed
echo Setup failed. Read the error above and the troubleshooting section in README.md.
pause
exit /b 1
