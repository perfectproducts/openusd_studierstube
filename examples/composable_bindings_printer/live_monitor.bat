@echo off
:: The edge monitor: http://127.0.0.1:8720/
:: Shows what the adapter sends and what the edge publishes, live.
setlocal
cd /d "%~dp0"
title Edge monitor
start "" http://127.0.0.1:8720/
uv run scripts/edge_monitor.py --state .runtime/printer %*
