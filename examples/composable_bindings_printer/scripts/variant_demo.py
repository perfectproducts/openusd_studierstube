"""Chapter 18: switch representations at runtime and show what does not change.

    uv run scripts/variant_demo.py checkpoints/18/twin.usda
"""
import sys
from pathlib import Path

from pxr import Usd, UsdGeom

sys.path.insert(0, str(Path(__file__).resolve().parent))
import twinlib  # noqa: E402

P1, P2 = "/World/Shopfloor/Printer_01", "/World/Shopfloor/Printer_02"


def geometry(prim):
    geo = prim.GetChild("Geometry")
    names = [p.GetName() for p in geo.GetChildren()]
    size = UsdGeom.BBoxCache(Usd.TimeCode.Default(), ["default", "render"]).ComputeLocalBound(geo)
    return names, tuple(round(v, 2) for v in size.ComputeAlignedRange().GetSize())


stage = twinlib.open_stage(sys.argv[1] if len(sys.argv) > 1 else "checkpoints/18/twin.usda")
printer = stage.GetPrimAtPath(P1)
variant = printer.GetVariantSet("representation")
twinlib.set_live_value(stage, P1, "printer.chamberTemperature", 65.0)  # SIMULATED reading
before = printer.GetAssetInfo()
for selection in ("simplified", "simulation", "detailed"):
    with Usd.EditContext(stage, stage.GetSessionLayer()):
        variant.SetVariantSelection(selection)
    names, size = geometry(printer)
    print(f"{P1} representation={variant.GetVariantSelection():<10} Geometry children={names} size={size}")
    print(f"    identity unchanged={printer.GetAssetInfo() == before}"
          f"  StatusLight={bool(printer.GetChild('StatusLight'))}"
          f"  live:chamberTemperature={printer.GetAttribute('live:chamberTemperature').Get()}"
          f"  resolves={twinlib.resolve(twinlib.build_index(stage)[0], 'print_farm', 'PRN-01')}")
print(f"{P2} representation={stage.GetPrimAtPath(P2).GetVariantSet('representation').GetVariantSelection()}"
      " (independent selection)")
