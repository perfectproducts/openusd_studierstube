"""Chapter 08: the index in its smallest form (see twinlib.build_index for the checked version)."""
import sys
from pxr import Usd

stage = Usd.Stage.Open(sys.argv[1] if len(sys.argv) > 1 else "checkpoints/08/twin.usda",
                       Usd.Stage.LoadNone)  # identities need no payload: room and geometry stay unloaded
index = {}
for prim in stage.Traverse():
    for system, entry in prim.GetAssetInfo().get("sourceIds", {}).items():
        index.setdefault((system, entry["id"]), []).append(prim.GetPath())
print(index[("print_farm", "PRN-01")])
print(index.get(("print_farm", "PRN-1"), "unmatched - no guessing"))
