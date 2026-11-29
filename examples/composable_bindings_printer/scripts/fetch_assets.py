"""Download the SimReady 3D printer and switch the tutorial to it (or back).

The tutorial works out of the box with a procedural fallback printer. This
script downloads NVIDIA's SimReady asset ``equipment_3d_printer_a01`` from the
Hugging Face dataset ``nvidia/simready-assets`` (license: CC-BY-4.0) into
``assets/vendor/`` (git-ignored) and rewrites ``assets/printer_detailed.usda``
so that the "detailed" geometry references it.

    uv run scripts/fetch_assets.py                 # USD layers only (~30 MB)
    uv run scripts/fetch_assets.py --textures      # plus textures (~0.9 GB)
    uv run scripts/fetch_assets.py --use procedural  # switch back, no download

Without textures the asset composes and renders untextured; usdview reports the
missing image files, which is expected.
"""
import argparse
import json
import sys
import urllib.request
from pathlib import Path

DATASET = "nvidia/simready-assets"
ASSET = "equipment_3d_printer_a01"
ROOT_USD = "simready_usd/sm_equipment_3d_printer_a01_01.usd"
API = f"https://huggingface.co/api/datasets/{DATASET}/tree/main/{ASSET}?recursive=true"
RESOLVE = f"https://huggingface.co/datasets/{DATASET}/resolve/main/{ASSET}/"

HERE = Path(__file__).resolve().parent.parent
ASSETS = HERE / "assets"
VENDOR = ASSETS / "vendor" / ASSET
DETAILED = ASSETS / "printer_detailed.usda"

# The SimReady asset (package 2026.10.09) is authored Z-up with metersPerUnit 1;
# its bounding box is about (-0.50, -0.50, 0) to (0.52, 0.50, 1.65), so the
# origin sits on the floor at the footprint centre and no corrective transform
# is needed. References do not convert units or up axis: if a future version
# changes this, normalise here, not in printer_type.usda.
SIMREADY_LAYER = """#usda 1.0
(
    defaultPrim = "Geometry"
    metersPerUnit = 1
    upAxis = "Z"
    doc = "Detailed printer geometry: NVIDIA SimReady equipment_3d_printer_a01 (CC-BY-4.0). Written by scripts/fetch_assets.py."
)

def Xform "Geometry" (
    # The SimReady root is kind=component. Below our /Printer component it must
    # not be a model again, so this stronger opinion demotes it.
    kind = "subcomponent"
    prepend references = @./vendor/equipment_3d_printer_a01/simready_usd/sm_equipment_3d_printer_a01_01.usd@
)
{
}
"""

PROCEDURAL_LAYER = """#usda 1.0
(
    defaultPrim = "Geometry"
    metersPerUnit = 1
    upAxis = "Z"
    doc = "Detailed printer geometry. Default: the procedural fallback. Run scripts/fetch_assets.py to use the SimReady asset instead."
)

def Xform "Geometry" (
    prepend references = @./procedural_printer.usda@
)
{
}
"""


def wanted(path, textures):
    if "/.thumbs/" in path:
        return False
    if path.endswith((".png", ".jpg", ".jpeg", ".exr")):
        return textures
    return True


def download(textures):
    with urllib.request.urlopen(API, timeout=60) as response:
        listing = json.load(response)
    files = [f for f in listing if f["type"] == "file" and wanted(f["path"], textures)]
    total = sum(f.get("size", 0) for f in files)
    print(f"Downloading {len(files)} files ({total / 1e6:.0f} MB) into {VENDOR}")
    for f in files:
        relative = f["path"][len(ASSET) + 1:]
        target = VENDOR / relative
        if target.exists() and target.stat().st_size == f.get("size"):
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        print("  ", relative)
        urllib.request.urlretrieve(RESOLVE + relative, target)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--use", choices=["simready", "procedural"], default="simready")
    parser.add_argument("--textures", action="store_true", help="also download texture images")
    args = parser.parse_args()
    if args.use == "simready":
        download(args.textures)
        if not (VENDOR / ROOT_USD).exists():
            sys.exit("Download incomplete: root USD missing")
        DETAILED.write_text(SIMREADY_LAYER, encoding="utf-8")
        print(f"{DETAILED.name} now references the SimReady asset.")
        print("Attribution: NVIDIA SimReady Assets, equipment_3d_printer_a01, CC-BY-4.0, "
              "https://huggingface.co/datasets/nvidia/simready-assets")
    else:
        DETAILED.write_text(PROCEDURAL_LAYER, encoding="utf-8")
        print(f"{DETAILED.name} now references the procedural fallback printer.")


if __name__ == "__main__":
    main()
