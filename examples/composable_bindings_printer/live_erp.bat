@echo off
:: The mock ERP: http://127.0.0.1:8730/
:: Equipment records and the next production order per machine (chapter 16).
setlocal
cd /d "%~dp0"
title ERP (mock)
start "" http://127.0.0.1:8730/
uv run scripts/erp_mock.py %*
