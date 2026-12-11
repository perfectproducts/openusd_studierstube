@echo off
:: The fleet manager's adapter: webhook in (port 8711), ingestion requests out to the edge.
::   live_adapter.bat              (posts to the edge service)
::   live_adapter.bat --dry-run    (chapter 10: map only, send nothing)
setlocal
cd /d "%~dp0"
title Live adapter
uv run scripts/live_adapter.py --state .runtime/printer %*
