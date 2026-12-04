"""Download the SimReady 3D printer and switch the tutorial to it (or back).

The tutorial works out of the box with a procedural fallback printer. This
script downloads NVIDIA's SimReady asset ``equipment_3d_printer_a01`` from the
Hugging Face dataset ``nvidia/simready-assets`` (license: CC-BY-4.0) into
``assets/vendor/`` (git-ignored) and rewrites ``assets/printer_detailed.usda``
so that the "detailed" geometry references it.

    uv run scripts/fetch_assets.py                 # USD layers only (~30 MB)
    uv run scripts/fetch_assets.py --textures      # plus textures (~0.9 GB)
    uv run scripts/fetch_assets.py --use procedural  # switch back, no download
    uv run scripts/fetch_assets.py --shopfloor     # plus the furniture of the shop-floor scene

``--shopfloor`` also downloads the four SimReady furniture packages that the
shop-floor scene in ``assets/shopfloor/`` references (tables, rack, tool cart,
bin), pinned to the dataset commit the scene was built with. Add
``--textures`` for their textures (~0.6 GB more).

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
# Furniture of assets/shopfloor/, at the dataset commit the scene was built with.
SHOPFLOOR_ASSETS = [
    "table_metal_stainless_a03",
    "storage_shelf_basic_a01",
    "equipment_mechanic_tool_cart_g01",
    "wasteManagement_trashBin_wheeled_a01",
]
SHOPFLOOR_REVISION = "653d91e182011f357cf1644013cc94ddf194d349"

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


def download(textures, asset=ASSET, revision="main"):
    api = f"https://huggingface.co/api/datasets/{DATASET}/tree/{revision}/{asset}?recursive=true"
    resolve = f"https://huggingface.co/datasets/{DATASET}/resolve/{revision}/{asset}/"
    vendor = ASSETS / "vendor" / asset
    with urllib.request.urlopen(api, timeout=60) as response:
        listing = json.load(response)
    files = [f for f in listing if f["type"] == "file" and wanted(f["path"], textures)]
    total = sum(f.get("size", 0) for f in files)
    print(f"Downloading {len(files)} files ({total / 1e6:.0f} MB) into {vendor}")
    for f in files:
        relative = f["path"][len(asset) + 1:]
        target = vendor / relative
        if target.exists() and target.stat().st_size == f.get("size"):
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        print("  ", relative)
        urllib.request.urlretrieve(resolve + relative, target)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--use", choices=["simready", "procedural"], default="simready")
    parser.add_argument("--textures", action="store_true", help="also download texture images")
    parser.add_argument("--shopfloor", action="store_true",
                        help="also download the furniture of the shop-floor scene (assets/shopfloor/)")
    args = parser.parse_args()
    if args.shopfloor:
        for asset in SHOPFLOOR_ASSETS:
            download(args.textures, asset, SHOPFLOOR_REVISION)
        print("Attribution: NVIDIA SimReady Assets (" + ", ".join(SHOPFLOOR_ASSETS) + "), CC-BY-4.0, "
              "https://huggingface.co/datasets/nvidia/simready-assets")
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
