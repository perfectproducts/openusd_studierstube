"""Compile both FMUs with MSVC and package them (FMI 2.0 co-simulation, win64, sources included)."""
import ctypes, pathlib, re, shutil, subprocess, sys, zipfile, uuid
import fmpy
ROOT = pathlib.Path(__file__).resolve().parent; BUILD = ROOT / "build"; DIST = ROOT / "dist"
MODELS = {
    "VHF680_Controller": (ROOT / "controller/controller.cpp", [ROOT / "controller/klartext.h"], "Klartext (iTNC 530 dialect) path controller of the ABENE VHF-680 CNC", [ROOT.parent / "programs/xmas_tree.h"]),
    "CNC_Milling_SDF": (ROOT / "milling/milling.cpp", [], "Material removal by continuous boolean subtraction on a signed distance field", []),
}
UNITS = {"mm": 'm="1" factor="0.001"', "m": 'm="1"', "s": 's="1"', "1/s": 's="-1"', "mm/min": 'm="1" s="-1" factor="1.6666666666666667e-05"', "m/s2": 'm="1" s="-2"', "1/min": 's="-1" factor="0.016666666666666666"',
         "1/(min.s)": 's="-2" factor="0.016666666666666666"', "%": 'factor="0.01"', "deg": 'rad="1" factor="0.017453292519943295"', "mm3": 'm="3" factor="1e-09"', "cm3/min": 'm="3" s="-1" factor="1.6666666666666667e-08"',
         "N": 'kg="1" m="1" s="-2"', "N.m": 'kg="1" m="2" s="-2"', "N/mm2": 'kg="1" m="-1" s="-2" factor="1000000"', "kW": 'kg="1" m="2" s="-3" factor="1000"'}

def vcvars():
    w = pathlib.Path(r"C:\Program Files (x86)\Microsoft Visual Studio\Installer\vswhere.exe")
    out = subprocess.run([w, "-latest", "-products", "*", "-requires", "Microsoft.VisualStudio.Component.VC.Tools.x86.x64", "-property", "installationPath"], capture_output=True, text=True).stdout.strip()
    return pathlib.Path(out) / r"VC\Auxiliary\Build\vcvars64.bat"

def build(name):
    src, extra, desc, res = MODELS[name]; b = BUILD / name; b.mkdir(parents=True, exist_ok=True); DIST.mkdir(exist_ok=True)
    inc = pathlib.Path(fmpy.__file__).parent / "c-code"; hdr = ROOT / "common/fmi2_model.h"
    guid = "{" + str(uuid.uuid5(uuid.NAMESPACE_URL, name + "".join(p.read_text(encoding="utf8") for p in [src, hdr, *extra]))) + "}"
    bat = b / "build.bat"
    bat.write_text(f'@echo off\ncall "{vcvars()}" >nul\ncd /d "{b}"\ncl /nologo /std:c++17 /O2 /fp:fast /EHsc /MT /LD /utf-8 /D_CRT_SECURE_NO_WARNINGS /DNOMINMAX "/DCNC_GUID=\\"{guid}\\"" /I"{inc}" /I"{hdr.parent}" /I"{src.parent}" "{src}" /Fe:{name}.dll\n')
    r = subprocess.run(["cmd", "/c", str(bat)], capture_output=True, text=True, encoding="cp850", errors="replace")
    if r.returncode: print(r.stdout[-6000:], r.stderr); sys.exit(1)
    dll = ctypes.CDLL(str(b / f"{name}.dll")); dll.cncDescribe.restype = ctypes.c_char_p; body = dll.cncDescribe().decode()
    ctypes.windll.kernel32.FreeLibrary(ctypes.c_void_p(dll._handle))
    used = sorted(set(re.findall(r' unit="([^"]+)"', body)))
    units = "  <UnitDefinitions>\n" + "".join(f'    <Unit name="{u}"><BaseUnit {UNITS[u]}/></Unit>\n' for u in used) + "  </UnitDefinitions>\n"
    xml = f'<?xml version="1.0" encoding="UTF-8"?>\n<fmiModelDescription fmiVersion="2.0" modelName="{name}" guid="{guid}" description="{desc}" version="1.0.0" generationTool="build_fmus.py" variableNamingConvention="flat" numberOfEventIndicators="0">\n  <CoSimulation modelIdentifier="{name}" canHandleVariableCommunicationStepSize="true"/>\n{units}  <DefaultExperiment startTime="0" stopTime="60" stepSize="0.02"/>\n{body}</fmiModelDescription>\n'
    out = DIST / f"{name}.fmu"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("modelDescription.xml", xml); z.write(b / f"{name}.dll", f"binaries/win64/{name}.dll")
        for p in [src, hdr, *extra]: z.write(p, f"sources/{p.name}")
        for p in res:
            if p.exists(): z.write(p, f"resources/{p.name}")
    from fmpy.validation import validate_fmu
    print(name, "->", out, "| validation:", validate_fmu(str(out)) or "no problems")

for n in sys.argv[1:] or MODELS: build(n)
