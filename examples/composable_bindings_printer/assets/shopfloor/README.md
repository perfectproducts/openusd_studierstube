# Shop-floor scene

A 10 × 8 m fabrication lab, the setting of the tutorial's print shop: preparation tables at the windows, an inspection station, a steel rack, a tool cart, a bin, filament spools and two floor-standing printers. Z-up, metres, floor at Z = 0. The front wall and the roof are left open, so you can look in.

It is **visual scenery and a layout study**. The two printers in it are a fit check, not the tutorial's twin: they carry no identity, no bindings and no live state, and their status spheres and the "TWIN / LIVE" screen are static props. Physics, collision and clearances are not set up or checked.

To see the tutorial's own printers (checkpoint 18, with their identities and bindings) in this room, open `../../scenes/shopfloor_twin.usda`.

## Files

| File | Role |
|---|---|
| `Shopfloor_printer_fit.usda` | **Open this one.** Adds the two printers (`/Shopfloor/TutorialPrinters/Printer_01` and `_02`, 2 m apart, doors to the aisle) and their preview materials, and moves the two extraction ducts over the printers' rear tops, down to a collar on each cabinet |
| `Shopfloor_simready.usda` | SimReady furniture and the five spools; variant set `furniture = simready \| fallback` on `/Shopfloor` |
| `Shopfloor_floor_ready.usdc` | Room, procedural fallback furniture, props, lights and cameras |
| `FilamentSpool/` | The spool asset, with variant sets `detail` and `filamentColor`; see its README |
| `textures/color_A5C4E2.exr` | A one-colour texture used by the room |
| `scene_manifest.json`, `simready_assets.json` | Prim paths, placements and bounds of the reusable elements |

Composition: `Shopfloor_printer_fit.usda` sublayers `Shopfloor_simready.usda`, which sublayers `Shopfloor_floor_ready.usdc`.

Cameras: `/Shopfloor/Camera_shopfloor/Camera` (overview) and `/Shopfloor/Camera_human_eye/Camera_001` (eye level).

## The SimReady packages

The printer and the furniture reference NVIDIA SimReady packages in `../vendor/` (git-ignored), the same folder the tutorial's printer uses. Fetch them with:

```powershell
uv run scripts/fetch_assets.py --shopfloor              # OpenUSD layers + MDL
uv run scripts/fetch_assets.py --shopfloor --textures   # plus textures (~1.5 GB in all)
```

Without textures, the scene composes and renders, but the furniture is untextured. The scene's layers replace the packages' MDL shaders with `UsdPreviewSurface` materials, so the MDL files the packages refer to need not resolve.

## Credits

* Room, props and filament spools: modelled for the OpenUSD Studierstube.
* `equipment_3d_printer_a01`, `table_metal_stainless_a03`, `storage_shelf_basic_a01`, `equipment_mechanic_tool_cart_g01`, `wasteManagement_trashBin_wheeled_a01`: **NVIDIA SimReady Assets**, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), from [nvidia/simready-assets](https://huggingface.co/datasets/nvidia/simready-assets) (furniture at dataset commit `653d91e`). Changed: placement, uniform scale and grounding, physics variants disabled, preview materials for renderer compatibility. These changes are not a new SimReady conformance validation. Each package's license is in its `.metadata/` folder after the download.
