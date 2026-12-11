@echo off
:: Start the whole live print shop in one window: edge service, edge monitor,
:: adapter, fleet manager and ERP, and open the fleet manager and the monitor. Ctrl+C stops everything.
::   live_all.bat                  (contract contracts\base_14)
::   live_all.bat base_11          (any folder in contracts\)
setlocal
cd /d "%~dp0"
set "CONTRACT=%~1"
if "%CONTRACT%"=="" set "CONTRACT=base_14"
uv run scripts/run_live.py --contract contracts/%CONTRACT% --open
