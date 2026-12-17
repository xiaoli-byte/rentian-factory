@echo off
setlocal
title Rentian 3D Live
cd /d "%~dp0"
node "%~dp0campus-src\monitor\start.mts"
if errorlevel 1 pause
endlocal
