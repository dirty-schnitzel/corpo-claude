:; "${CLAUDE_PLUGIN_ROOT}/bin/corpo" hook session-start 2>/dev/null; exit 0 #
@echo off
rem One file that both a POSIX shell and cmd can run, because Claude Code starts a hook's command line with sh on
rem macOS and Linux, with Git Bash on Windows, and with PowerShell on a Windows without Git Bash. In all of them
rem  . "this file"  works: a POSIX shell reads the first line and leaves there, PowerShell hands the file to cmd,
rem and cmd takes the first line for a label. A hook must never disturb a session, so errors are dropped here;
rem a missing Python is reported by the first corpo command that a skill runs.
call "%~dp0..\bin\corpo.cmd" hook session-start 2>nul
exit /b 0
