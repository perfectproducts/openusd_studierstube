@echo off
:: Open an OpenUSD file in usdview from NVIDIA's prebuilt OpenUSD binaries.
::   usd_view.bat checkpoints\03\shopfloor.usda
::   usd_view.bat checkpoints\18\twin.usda --unloaded
:: All arguments go to usdview (usd_view.bat --help lists its options).
:: Set USD_ROOT to the folder you unpacked the binaries to (default: C:\usd_root).
setlocal

if not defined USD_ROOT set "USD_ROOT=C:\usd_root"
set "LAUNCHER=%USD_ROOT%\scripts\usdview.bat"

if not exist "%LAUNCHER%" (
    echo usdview launcher not found: %LAUNCHER%
    echo Download NVIDIA's prebuilt OpenUSD binaries from https://developer.nvidia.com/usd
    echo and set USD_ROOT to the folder you unpacked them to, for example:
    echo     set USD_ROOT=D:\tools\usd_root
    exit /b 1
)

if "%~1"=="" (
    echo Usage: %~nx0 ^<file.usda^> [usdview options]
    echo Example: %~nx0 checkpoints\03\shopfloor.usda
    exit /b 1
)

call "%LAUNCHER%" %*
exit /b %errorlevel%