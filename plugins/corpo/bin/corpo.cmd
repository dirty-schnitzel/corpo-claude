@echo off
rem Starts the corpo tools (tools\corpo.py) with the first Python 3.9 or newer that really runs. See the file
rem "corpo" beside this one: the same for PowerShell and cmd. The exit code passes through; 3 means "no Python".
setlocal
set "PYTHON_MANAGER_AUTOMATIC_INSTALL=false"
set "PROBE=import sys; sys.exit(sys.version_info < (3, 9))"
set "RUN=python"
call python -c "%PROBE%" <nul >nul 2>nul && goto run
set "RUN=py -3"
call py -3 -c "%PROBE%" <nul >nul 2>nul && goto run
set "RUN=python3"
call python3 -c "%PROBE%" <nul >nul 2>nul && goto run
echo corpo needs Python 3.9 or newer and found none: install it from https://www.python.org/downloads/ and open a new terminal. 1>&2
exit /b 3
:run
%RUN% "%~dp0..\tools\corpo.py" %*
exit /b %ERRORLEVEL%
