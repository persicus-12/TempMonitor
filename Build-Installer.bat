@echo off
setlocal
cd /d "%~dp0"
title TempMonitor Windows Installer Builder
py -3.12 build_release.py --installer
set "RESULT=%ERRORLEVEL%"
if "%RESULT%"=="0" (
    explorer.exe "%CD%\release"
) else (
    echo.
    echo Build failed. Read the error above. Python 3.12 x64 and Inno Setup 6 are required.
)
pause
exit /b %RESULT%
