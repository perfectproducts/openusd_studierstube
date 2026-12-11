@echo off
:: Switch the running edge service to another contract, or add a fragment, without restarting.
::   live_contract.bat base_17          (replace: contract and its printer catalog)
::   live_contract.bat +extruder_15     (add a fragment)
::   live_contract.bat -extruder_15     (remove a fragment)
setlocal
cd /d "%~dp0"
set "ARG=%~1"
if "%ARG%"=="" (
    uv run python reference_sample/reference.py configure --status --state .runtime/printer
    exit /b %errorlevel%
)
set "FIRST=%ARG:~0,1%"
if "%FIRST%"=="+" (
    uv run python reference_sample/reference.py configure --add contracts/%ARG:~1% --state .runtime/printer
) else if "%FIRST%"=="-" (
    uv run python reference_sample/reference.py configure --remove contracts/%ARG:~1% --state .runtime/printer
) else (
    uv run python reference_sample/reference.py configure --set contracts/%ARG% --bindings contracts/%ARG%/bindings.json --state .runtime/printer
)
exit /b %errorlevel%
