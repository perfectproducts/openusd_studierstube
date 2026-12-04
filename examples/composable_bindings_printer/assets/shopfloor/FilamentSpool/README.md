# Filament spool

Procedurally modelled in Blender. 200 mm outside diameter, 64 mm nominal width, 52 mm centre bore. Graphite plastic flanges, 12 open spokes per flange, wound filament surface and a short 1.75 mm feed end. Approximate visual prop, not a manufacturing specification.

FilamentSpool.usda is the reusable USD asset. Keep detailed.usdc and lightweight.usdc beside it. Variants on /Spool:
- detail: detailed (6,897 polygons) or lightweight (1,089 polygons).
- filamentColor: petrol, orange, ivory or green.

FilamentSpool.blend contains the detailed editable model. No external textures; shared UsdPreviewSurface PBR materials. The winding uses surface ridges, not individually modelled filament turns. No collision/rigid-body setup.

Five spool references were added to Shopfloor_simready.usda: three on the preparation table and two stacked near the shelf. Shopfloor_simready.blend was refreshed. Close-up and scene rendered through the local ovrtx service and visually inspected.
