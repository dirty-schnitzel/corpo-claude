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
rem Look further before giving up: see the file "corpo" beside this one.
set "FOUND="
for /f "delims=" %%P in ('where python python3 python3.14 python3.13 python3.12 python3.11 python3.10 python3.9 2^>nul') do call :try "%%P" && goto run
for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python3*" "%USERPROFILE%\.pyenv\pyenv-win\versions\3.*") do if exist "%%D\python.exe" call :try "%%D\python.exe" && goto run
if defined FOUND (set "FOUND=only %FOUND:~2%") else set "FOUND=none"
setlocal EnableDelayedExpansion
echo corpo needs Python 3.9 or newer and found !FOUND!: install it from https://www.python.org/downloads/ and open a new terminal. 1>&2
exit /b 3
:try
rem %1 is a full path. What is no use is remembered for the message. A file without one of these endings is
rem no program: Windows would open it with some other one.
if /i not "%~x1"==".exe" if /i not "%~x1"==".cmd" if /i not "%~x1"==".bat" exit /b 1
set "RUN="%~1""
call "%~1" -c "%PROBE%" <nul >nul 2>nul && exit /b 0
set "HAS="
for /f "tokens=1,2" %%V in ('call "%~1" -c "import sys; print('corpo', '%%d.%%d.%%d' %% sys.version_info[:3])" 2^>nul ^<nul') do if "%%V"=="corpo" set "HAS=%%W"
if not defined HAS set "HAS=does not run"
set "FOUND=%FOUND%, %~1 (%HAS%)"
exit /b 1
:run
%RUN% "%~dp0..\tools\corpo.py" %*
exit /b %ERRORLEVEL%
