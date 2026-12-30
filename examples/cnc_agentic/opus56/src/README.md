# ABENE VHF-680: SimReady CNC machine with controller and milling FMUs

A SimReady OpenUSD model of the ABENE VHF-680 milling machine. It carries two FMI 2.0 co-simulation FMUs:

| FMU | What it does |
|---|---|
| `VHF680_Controller.fmu` | Reads a Heidenhain Klartext program (`.h`), applies tool compensation, plans the motion within the machine's limits and outputs axis positions, spindle and status |
| `CNC_Milling_SDF.fmu` | Removes material continuously: `stock = max(stock, -swept tool)` on a signed distance field. Outputs volume, force, spindle load, collisions and the surface mesh |

## Set up

```
py -3.12 -m venv .venv
.venv\Scripts\pip install -r requirements.txt
```

## Run a program

```
.venv\Scripts\python run_simulation.py programs\contour_plate.h
.venv\Scripts\python run_simulation.py part.h --workpiece casting.usd --offset 0 0 -20 --voxel 0.3 --speedup 4
.venv\Scripts\python run_simulation.py programs\drill_flange.h --cylinder
```

Without `--workpiece`, the stock is the program's `BLK FORM`. Workpieces can be closed USD, OBJ or STL meshes (OBJ and STL in mm). `--tools` takes a JSON tool table such as `programs/tools.json`.

Results are written to `out/<program>/`:

| File | Content |
|---|---|
| `simulation.usda` | Machine, vise, tools, axis motion and material removal over time. Needs `workpiece_anim.usdc` and `head_cable.usdc` beside it and `out/asset` |
| `final_workpiece.usdc` | The finished part as one mesh, in metres |
| `telemetry.csv`, `report.json` | Signals over time, and a summary |

## Christmas tree program

`programs/xmas_tree.h` is the finished CNC program. The first two commands under "Rebuild everything" regenerate it; the second one runs both FMUs to lower the feed where load or force is too high. To simulate it:

```
.venv\Scripts\python run_simulation.py programs\xmas_tree.h --tools programs\tools.json
```

## Rebuild everything

```
.venv\Scripts\python programs\cam_xmas_tree.py                                        # writes xmas_tree.h
.venv\Scripts\python -m cncsim.feedopt programs\xmas_tree.h programs\tools.json       # always after the line above
.venv\Scripts\python fmu\build_fmus.py                                                # needs MSVC
.venv\Scripts\python -m cncsim.machine                                                # writes out\asset
.venv\Scripts\python -m pytest tests
```

## What is measured and what is estimated

- **From the data sheet:** travels, rapid and spindle speeds, spindle power, table size and slots, load, total weight, head swivel range.
- **Estimated from photos or experience:** shape and size of the enclosure, column, head and console; which slide carries which axis; mass per link; drive gains; accelerations; cutting force coefficients.
- **Christmas tree:** the outline is measured from the film. Its scale (100 x 150 mm block) assumes that the roughing cutter is 10 mm in diameter. Block height is 55 mm.
- **Vise and tool holders:** modelled after the film, not after a specific product.

## Limits

- The FMUs contain Windows 64-bit binaries only. The C++ sources are included in them.
- The controller supports the blocks used in the example programs and common contour, drilling and Q-parameter functions, in mm and with tool axis Z. Anything else stops with an error and line number instead of being skipped.
- `tests/test_clearance.py` checks that no moving parts of the machine cut through each other over their travel. It also checks hoses and cables against the parts that carry them. The head cable is flexible: `simulation.usda` bends it with the ram (`head_cable.usdc`), while the asset itself shows it for the middle position.
- `tests/test_tools.py` checks that the cutters have a right-hand helix and that `M3` turns the spindle clockwise seen from above. `M4` is accepted, but the controller treats it like `M3`.
- Swivelled-head machining works in the milling FMU, but the controller does not drive the head.
- The USD asset describes how the FMUs connect to its joints (`/Simulation`, `fmi:*` attributes). USD has no standard for this, so Omniverse does not run the FMUs by itself. `run_simulation.py` does.
- `simulation.usda` replays the motion, so rigid-body physics is switched off in that file. The asset itself keeps its physics.
- The final mesh can contain a few non-manifold edges where two surfaces touch within one voxel (none on the tree).

## License

GNU Affero General Public License v3.0 (AGPL-3.0-only), copyright 2026 SyncTwin GmbH. You may use and change this work. If you pass it on, or let others use a changed version over a network, you must provide the source under the same license. See `LICENSE` and `NOTICE` in `examples/cnc_agentic` for the full terms and what they do not cover.
