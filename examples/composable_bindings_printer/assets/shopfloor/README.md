# Shop-floor scene

A 10 × 8 m fabrication lab, the setting of the tutorial's print shop: preparation tables at the windows, an inspection station, a steel rack, a tool cart, a bin and filament spools, with two printer stations against the back wall. Z-up, metres, floor at Z = 0. The front wall and the roof are left open, so you can look in.

It is **visual scenery**. Physics, collision and clearances are not set up or checked, and the "TWIN / LIVE" screen is a static prop.

From chapter 03 on, the tutorial's `shopfloor.usda` brings `Shopfloor_environment.usda` in as a payload at `/World/Shopfloor/Environment`, and places its own printers at the two stations, (−1.45, 2.4, 0) and (0.55, 2.4, 0). Chapter 03 explains why it is a payload, and how a real-world twin would get its building instead.

## Files

| File | Role |
|---|---|
| `Shopfloor_environment.usda` | **The room, without printers**: what the tutorial's payload brings in. Moves the two extraction ducts down to a collar over each station |
| `Shopfloor_printer_fit.usda` | The room with two placeholder printers (`/Shopfloor/TutorialPrinters`), the layout study the stations were planned with |
| `Shopfloor_simready.usda` | SimReady furniture and the five spools; variant set `furniture = simready \| fallback` on `/Shopfloor` |
| `Shopfloor_floor_ready.usdc` | Room, procedural fallback furniture, props, lights and cameras |
| `FilamentSpool/` | The spool asset, with variant sets `detail` and `filamentColor`; see its README |
| `textures/color_A5C4E2.exr` | A one-colour texture used by the room |
| `scene_manifest.json`, `simready_assets.json` | Prim paths, placements and bounds of the reusable elements |

Composition: `Shopfloor_printer_fit.usda` sublayers `Shopfloor_environment.usda`, which sublayers `Shopfloor_simready.usda`, which sublayers `Shopfloor_floor_ready.usdc`.

Cameras: `/Shopfloor/Camera_shopfloor/Camera` (overview) and `/Shopfloor/Camera_human_eye/Camera_001` (eye level). Through the tutorial's payload they are at `/World/Shopfloor/Environment/…`.

## The SimReady packages

The furniture and the placeholder printers reference NVIDIA SimReady packages in `../vendor/` (git-ignored), the same folder the tutorial's printer uses. `scripts/fetch_assets.py` fetches them together with the printer; add `--textures` for the textures (~1.5 GB in all).

Without the packages the room still loads, without its furniture. Without textures, the furniture is untextured. The scene's layers replace the packages' MDL shaders with `UsdPreviewSurface` materials where needed for the renderer.

## Credits

* Room, props and filament spools: modelled for the OpenUSD Studierstube.
* `equipment_3d_printer_a01`, `table_metal_stainless_a03`, `storage_shelf_basic_a01`, `equipment_mechanic_tool_cart_g01`, `wasteManagement_trashBin_wheeled_a01`: **NVIDIA SimReady Assets**, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), from [nvidia/simready-assets](https://huggingface.co/datasets/nvidia/simready-assets) (furniture at dataset commit `653d91e`). Changed: placement, uniform scale and grounding, physics variants disabled, preview materials for renderer compatibility. These changes are not a new SimReady conformance validation. Each package's license is in its `.metadata/` folder after the download.
