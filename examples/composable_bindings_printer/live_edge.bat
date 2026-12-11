@echo off
:: The edge service (NVIDIA's reference sample): validates, decides alarms, publishes events.
::   live_edge.bat                 (contract contracts\base_14)
::   live_edge.bat base_17
:: Start it first: the adapter, the monitor and the 3D view read .runtime\printer.
setlocal
cd /d "%~dp0"
set "CONTRACT=%~1"
if "%CONTRACT%"=="" set "CONTRACT=base_14"
title Edge service (%CONTRACT%)
uv run python reference_sample/reference.py serve --config contracts/%CONTRACT% --state .runtime/printer
