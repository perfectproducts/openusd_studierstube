"""Chapter 08: the index in its smallest form (see twinlib.build_index for the checked version)."""
import sys
from pxr import Usd

stage = Usd.Stage.Open(sys.argv[1] if len(sys.argv) > 1 else "checkpoints/08/twin.usda",
                       Usd.Stage.LoadNone)  # identities need no payload: room and geometry stay unloaded
index = {}
for prim in stage.Traverse():
    for system, entry in prim.GetAssetInfo().get("sourceIds", {}).items():
        # setdefault returns the list stored under the key, creating an empty one
        # for a key seen for the first time; append adds this prim's path to it
        index.setdefault((system, entry["id"]), []).append(prim.GetPath())
print(index[("print_farm", "PRN-01")])
print(index.get(("print_farm", "PRN-1"), "unmatched - no guessing"))
