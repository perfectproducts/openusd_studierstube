@echo off
:: The mock fleet manager: http://127.0.0.1:8710/
:: Simulates PRN-01, PRN-02 and PRN-07 and publishes their records to the adapter.
::   live_fleet.bat
::   live_fleet.bat --interval 1 --extruder
setlocal
cd /d "%~dp0"
title Fleet manager (mock)
start "" http://127.0.0.1:8710/
uv run scripts/fleet_manager.py %*
