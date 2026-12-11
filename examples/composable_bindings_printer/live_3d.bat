@echo off
:: The live 3D view (ovui + ovrtx): follows the edge service and colours the status lights.
::   live_3d.bat                                (checkpoints\17\twin.usda, both printers)
::   live_3d.bat checkpoints\14\twin.usda
:: Needs an NVIDIA RTX GPU and the viewer's own environment, see ovui_viewer\README.md.
setlocal
cd /d "%~dp0"
set "PY=.venv-viewer\Scripts\python.exe"
if not exist "%PY%" (
    echo The viewer environment is missing. Create it once with:
    echo     uv venv .venv-viewer --python 3.12
    echo     uv pip install --python .venv-viewer/Scripts/python.exe -r ovui_viewer/requirements.txt
    exit /b 1
)
set "STAGE=%~1"
if "%STAGE%"=="" set "STAGE=checkpoints\17\twin.usda"
"%PY%" ovui_viewer/viewer.py "%STAGE%" --state .runtime/printer
