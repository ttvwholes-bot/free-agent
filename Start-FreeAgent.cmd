@echo off
rem Free Agent launcher for Windows: runs free_agent.py with Python 3.
cd /d "%~dp0"
where py >nul 2>nul && (py -3 free_agent.py %* & goto end)
where python >nul 2>nul && (python free_agent.py %* & goto end)
echo Python 3 is not installed. Get it from https://www.python.org/downloads/ and tick "Add python.exe to PATH", then run this again.
:end
pause
