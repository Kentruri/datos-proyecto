@echo off
cd /d "%~dp0"
docker start aw-postgres >nul 2>&1
timeout /t 5 /nobreak >nul
start "" "AdventureWorks_TiempoReal\AdventureWorks.pbip"
