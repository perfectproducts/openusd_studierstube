"""Chapter 05: where should the integration's overlay sit, and when is it obsolete?

Composes the CDU's BMS ID three ways, each with the overlay strong (as in the
repository: above the hall) and weak (below it):

  today        commissioning has not authored a BMS ID for the CDU
  later, same  commissioning authors the same ID      -> the overlay is redundant
  later, new   commissioning authors a different ID   -> a conflict; who wins?

"Later" is simulated with an in-memory layer stacked on as_built.usda; no file changes.

    uv run scripts/overlay_order.py checkpoints/05
"""
import sys
from pathlib import Path

from pxr import Sdf, Usd

CDU = "/AIF/Hall1/WhiteSpace/Pod1/CDU_01"


def commissioning_update(bms_id):
    """What commissioning would add to as_built.usda for the CDU."""
    layer = Sdf.Layer.CreateAnonymous("as_built_update.usda")
    if bms_id:
        spec = Sdf.CreatePrimInLayer(layer, CDU)
        spec.specifier = Sdf.SpecifierOver
        spec.SetInfo("assetInfo", {"sourceIds": {"bms": {"id": bms_id}}})
    return layer


def compose(folder, overlay_strong, update):
    hall = Sdf.Layer.CreateAnonymous("hall.usda")
    hall.subLayerPaths = [update.identifier, str(folder / "AIF_Hall1.usda")]
    overlay = str(folder / "bms_overlay.usda")
    root = Sdf.Layer.CreateAnonymous("root.usda")
    root.subLayerPaths = [overlay, hall.identifier] if overlay_strong else [hall.identifier, overlay]
    stage = Usd.Stage.Open(root)
    prim = stage.GetPrimAtPath(CDU)
    value = prim.GetAssetInfo()["sourceIds"].get("bms", {}).get("id")
    winner = next(Path(spec.layer.identifier).name if not spec.layer.anonymous else "as_built (update)"
                  for spec in prim.GetPrimStack()
                  if spec.HasInfo("assetInfo") and "bms" in spec.GetInfo("assetInfo").get("sourceIds", {}))
    # Audit: does the hall (without the overlay) already provide this key?
    hall_stage = Usd.Stage.Open(hall)
    hall_id = hall_stage.GetPrimAtPath(CDU).GetAssetInfo().get("sourceIds", {}).get("bms", {}).get("id")
    return value, winner, hall_id, (hall, root, stage, hall_stage)


def main():
    folder = Path(sys.argv[1] if len(sys.argv) > 1 else "checkpoints/05").resolve()
    overlay_id = "fws-bms:device/3001"
    cases = [("today", None), ("later, same", overlay_id), ("later, new", "fws-bms:device/3101")]
    print(f"overlay says {overlay_id}\n")
    print(f"{'situation':<13} {'hall says':<22} {'overlay':<7} {'composed bms.id':<22} {'from':<19} audit")
    for name, update_id in cases:
        update = commissioning_update(update_id)
        for strong in (True, False):
            value, winner, hall_id, _keep = compose(folder, strong, update)
            if hall_id is None:
                audit = "overlay needed"
            elif hall_id == overlay_id:
                audit = "REDUNDANT: remove the overlay"
            else:
                audit = "CONFLICT: hall and overlay disagree"
            print(f"{name:<13} {str(hall_id or '-'):<22} {'strong' if strong else 'weak':<7} "
                  f"{value:<22} {winner:<19} {audit}")


if __name__ == "__main__":
    main()
