# Two CNC simulations, one reference film

> **Follow-up experiment.** [See both toolpaths in CNC Simulator Pro](../verification.md), including the residual material in the GPT replay and the difference between recording duration and programmed feed time.

**A source review and controlled comparison of the Claude and GPT ABENE VHF-680 projects**

## Decision in brief

For a reusable CNC simulator, **I would start with Claude’s controller and milling engine**. They implement a wider range of programs and tools, and the milling engine measured a simple slot more consistently in a direct test. I would keep GPT’s explicit program-boundary handling, checks on the exported machine motion, stock-volume reconciliation and diagnostic views.

I would keep **both** Christmas trees as regression cases. They are different parts. Their middle wall sections differ in area by only 2.8%, yet only 38.2% of their combined footprint is common to both. A simulator can reproduce its own design very accurately while reconstructing the reference video differently.

Three findings changed my assessment after reading the reports.

1. **Grid alignment matters.** Shifting a slot sideways by 0.25 mm changed GPT’s volume error from +0.068% to +4.342% at its usual resolution. Claude stayed within 0.05% on all the matched slot cases.
2. **The reported rapid-cut event deserves a narrower interpretation.** In a finer replay, about 99% of the material in the flagged interval came off before the controller reported rapid motion.
3. **GPT’s displayed M3 direction is reversed under the convention tested by Claude.** The simulated cut is insensitive to rotation direction, so the existing volume and clearance checks could all pass.

Neither project has measured physical-machine data to establish which toolpath, cycle time, force estimate or outline matches the real job. The reference film is a source for the operation and part. It does not establish that the filmed machine is an ABENE.

## What I inspected and reran

I used Claude’s `docs/process.md` and GPT’s `ABENE-case-study.md` as starting points. I then read the controller, milling, program generation, simulation, model, validation and rendering code in the two projects. I inspected the four FMU archives, their XML variable declarations, both NC files, the exported OpenUSD workpieces, result records and MP4s.

For this comparison only, I used both implementations as test subjects. I left the two builds unchanged. The new measurements, plots and test scripts live in a separate comparison directory.

| Evidence | What was actually done |
|---|---|
| Fresh measurements | Sliced both final USD meshes at three heights, measured solid volumes, examined GPT’s flute geometry and checked its rotation keys against its recorded angle. |
| Matched experiments | Ran the two controller stacks on one right-angle path. Drove the two milling FMUs directly through the same slot at two spacings and two grid alignments. |
| Full and targeted replay | Reran Claude’s complete tree through both delivered FMUs at 20 ms. Replayed the suspect transition with 1 ms communication for an 80 ms window. |
| Existing evidence | Used the saved GPT full-run audit and previously reproduced stock history. Checked Claude’s validation JSON and inspected its test code. I did not repeat all 69 reported tests, rerun the NVIDIA validators or rerender the films. |

The companion ZIP contains the figures, raw numerical results and comparison scripts. Paths beginning with `claude/` or `gpt/independent/` refer to the original project directories. Quoted timings are simulated machining time unless labeled otherwise.

## 1. Comparing the parts before comparing the algorithms

| Quantity | Claude | GPT |
|---|---:|---:|
| Stock in the program, mm | 100 × 150 × 56 | 110 × 150 × 26 |
| Program Z range of stock, mm | −55 to +1 | −26 to 0 |
| Faced wall top / pocket floor, mm | 0 / −18 | −1 / −19 |
| Relief / remaining base, mm | 18 / 37 | 18 / 7 |
| Nominal wall thickness, mm | 4 | 4 |
| Tool diameters, mm | 50, 10, 6 | 42, 6, 5 |
| Numbered NC lines | 5,746 | 4,762 |
| Grid pitch, mm | 0.4 | 0.5 |
| Simulated cycle | 907.54 s | 1,331.49 s |
| Initial nominal volume | 840 cm³ | 429 cm³ |
| Removal counter | 239.874 cm³ | 267.137 cm³ |
| Final mesh volume, independently measured | 600.121 cm³ | 161.870 cm³ |
| Final USD mesh | Watertight, consistent winding | Watertight, consistent winding |

Claude’s narrative refers to a 55 mm block. Its `BLK FORM` adds 1 mm above Z zero. That resolves the apparent discrepancy with 840 cm³. Most of the final volume difference is material under the tree. Claude’s base alone occupies 555 cm³, versus 115.5 cm³ for GPT.

The 424-second difference in cycle time cannot establish which controller is faster. Tool sizes, feeds, stock, path lengths, retracts, depth strategy and simulated dynamics all change at once. A source line can also be a declaration or a subprogram call. Comparing source line counts to executed motion counts would mix different quantities.

### The same amount of wall in different places

I transformed both USD meshes into millimetres, triangulated Claude’s quads, aligned blank centres and set each machined wall top to zero. I intersected each mesh with horizontal planes and retained the holes. There was no fitted translation, rotation or scaling in the main comparison.

![Claude in teal, GPT in orange, and the shared region in navy. The two foot slots agree better than the upper branches.](sections.png)

| Depth below wall top | Claude wall area | GPT wall area | Intersection / union |
|---|---:|---:|---:|
| 1.23 mm | 2,506.87 mm² | 2,577.93 mm² | 38.23% |
| 9.13 mm | 2,507.03 mm² | 2,577.93 mm² | 38.23% |
| 16.83 mm | 2,507.07 mm² | 2,577.93 mm² | 38.23% |

The middle result independently reproduces Claude’s reported 2,507 mm². GPT spans about 106 mm across the foot and Claude about 96 mm. Both place the front edge near Y −69 mm. The upper branches and shoulders disagree much more. Stretching Claude’s width by 10% to match the assumed blank width raises middle overlap only to **43.24%**. The different proportions cannot be explained by that width assumption alone.

Thin walls make overlap sensitive to small offsets. A 2 mm lateral shift can displace half of a 4 mm wall. The 38.23% is agreement **between the two exported walls**, not either project’s accuracy against the film. GPT’s earlier 99.86% value compared its grid with its own design. Claude’s planned-versus-measured area check also uses its own target. Neither is an independent reference measurement.

### Where the paths diverged

Claude’s `programs/cam_xmas_tree.py` uses explicit tangent radii and an assumed 10 mm roughing cutter. That cutter cannot fit through the narrow neck. The generator splits the pockets, computes regions left by the larger tool and sends a 6 mm tool back to them. It finishes outside first, then inside, calling compensated contours at −9 and −18 mm.

GPT’s `contour.py` mirrors an estimated side profile, rounds it with polygon offsets and precomputes the tool-centre path. It uses a 6 mm rougher, three principal levels and a 5 mm finisher. The independent first trial left 21 isolated metal patches. GPT added cleanup paths at specific locations, then finished inside, outside and inside again. The replay verifies this particular result. Claude’s geometric calculation of remaining stock is more reusable if the profile or cutter changes.

The agents even inferred opposite finishing orders from the film. A common measured drawing and an agreed list of observable video events would resolve more than another round of visual tuning.

## 2. The controller boundary is the main architectural difference

| Function | Claude | GPT |
|---|---|---|
| Program interpretation | C++ inside `VHF680_Controller.fmu` | Python in `simulate.py` before `Controller.fmu` |
| Motion language | Lines, circular moves, helices, rounding, chamfers, RL/RR compensation, approach/departure, Q expressions, labels, selected cycles and free contours | Linear absolute and incremental XYZ, R0, tool and spindle state, feeds and simple label repeats |
| Path speed | Axis and curvature limits, junction speeds, reverse braking pass, acceleration limits and approximate servo tracking | Direction-dependent feed limit followed by constant-speed interpolation to each endpoint |
| Machine state | Start, hold, overrides, spindle ramp, tool-change delay, gauge length, coolant, line and diagnostic outputs | Host tracks spindle, tool and timing. FMU returns position and distance remaining |
| Communication | Normally 20 ms with approximately 1 ms internal controller updates | Variable intervals split at NC endpoints and requested frame times |
| Important limit | No jerk control. M4 shares M3’s spindle state. Arc travel checks sample points along the path. | No acceleration or following error. The controller cannot consume the NC file by itself. |

Claude’s `controller.cpp` plans the program in advance. Defaults include assumed acceleration of 1.2 m/s², 0.01 mm corner tolerance and a six-second change delay. It waits for 95% of spindle target before a cutting feed. Those assumptions are adjustable and make the output richer, but they have not been identified from the real machine.

GPT’s `model.cpp` advances by the lesser of the remaining distance and feed × elapsed seconds / 60. Its simplicity makes a missed endpoint easy to detect. It also permits an instantaneous change of direction, which makes the model unsuitable for predicting acceleration-dependent cycle time.

### Same-program corner experiment

I sent both stacks the same two 20 mm legs at 2,400 mm/min, turning 90° in air. I timed the section from halfway along the first leg to halfway along the second. This removes most startup and tool-change differences. Constant speed over that 20 mm takes 0.5000 s.

| Stack and output spacing | Midpoint to midpoint | Nearest sampled point to the corner |
|---|---:|---:|
| GPT, 1 ms with block boundaries | 0.50000 s | Below 0.000001 mm |
| Claude, 1 ms | 0.52343 s | 0.00569 mm |
| Claude, 20 ms | 0.52343 s | 0.05573 mm |

The extra 23.4 ms shows the cost of the modeled corner transition. Claude’s nearly tenfold change in nearest observed distance is a sampling effect. It does not mean the internal servo changed by a factor of ten. The milling FMU sees only the communicated poses. A straight sweep between them can bridge a turn the internal controller actually followed.

**What I would combine.** Keep Claude’s planner and publish intermediate path vertices or split steps when the motion mode changes. Preserve GPT’s explicit checks at NC endpoints. Distinguish the commanded corner, actual servo path and sampled path in the logs.

## 3. What comes inside each FMU

All four packages use FMI 2.0 co-simulation with Windows x64 DLLs. I counted the variables in each archive’s `modelDescription.xml`.

| FMU | Parameters | Inputs | Outputs |
|---|---:|---:|---:|
| Claude `VHF680_Controller` | 16 | 4 | 31 |
| GPT `Controller` | 0 | 4 | 4 |
| Claude `CNC_Milling_SDF` | 16 | 16 | 13 |
| GPT `Milling` | 4 | 5 | 4 |

The controllers’ identical input counts hide different contracts. Claude takes start, hold and two overrides, with the program path supplied as a parameter. GPT takes X, Y, Z and feed. They cannot be exchanged by renaming a file.

Claude generates the declarations from its C++ model, includes units, packages source inside both FMUs and bundles the tree program as a controller resource. The archived source files and program matched the working files byte for byte. GPT compiles one C++ source twice and builds a compact XML description in Python. Its ZIP carries the sources separately. Its host accesses the dense field through a custom `grid()` DLL export. Claude can write a final USD through a file parameter and streams changed bricks in its own `CNCM` format.

Neither approach gives a generic FMI viewer everything it needs to display the evolving surface. GPT requires a pointer adapter and Claude requires a stream reader. Both use a one-way coupling. The controller drives the cut. Claude’s force estimate does not deflect the tool or slow the axes during that run.

## 4. Stock removal and the controlled slot test

Both systems store negative values inside metal and use a running maximum to subtract a swept tool. Both can remove a continuous slot even when consecutive tool positions are farther apart than the cutter diameter. The important differences are the tool shape, the volume estimator and the surface reconstruction.

| Stage | Claude | GPT |
|---|---|---|
| Workpiece input | Box, cylinder or closed mesh. Warp converts USD, OBJ or STL to a sampled field. | Centred box or optional closed mesh voxelized and filled through Trimesh, then transformed into a field. |
| Cutting geometry | Finite cutting length, flat end, ball nose, corner radius and drill profiles. Can accept a fixed tilted axis. | Vertical flat end with an upward extension. The holder is checked separately. |
| Sweep | Closed forms for motion along or perpendicular to the tool axis. An 18-iteration golden-section search for oblique motion. Axis reorientation resets the sweep. | Projects onto the XY segment and evaluates the lowest covering tip for a ramp. Efficient for the supported shape. |
| State and volume | Scalar field and compressed normals. Fractional occupancy `clamp(0.5 − field / pitch, 0, 1)`. | Scalar field. Adds one cell volume when a sample crosses from inside to outside. |
| Surface | Normal-aware dual contouring with a regularized least-squares fit. Updates 16³ bricks. | Marching cubes on affected XY tiles through the full stock depth. Separate full-resolution final mesh. |
| Trade-off | More geometry and tool types, more state and a custom stream. | Shorter implementation and transparent accounting, with stronger sensitivity to grid placement. |

### A test with a known answer

I bypassed both controllers and drove each delivered milling FMU directly. The stock was 60 × 60 × 20 mm. A flat 10 mm cutter entered from outside the left edge, travelled 30 mm inside the blank to its centre and stopped at 6 mm depth. The slot consists of a rectangle plus a half disk. Its exact volume is **(30 × 10 + π × 5² / 2) × 6 = 2,035.61945 mm³**.

I used the slot geometry from Claude’s test suite, translated it to the common centred datum, matched pitch and then shifted the path by half a cell in Y. The shift leaves the theoretical volume unchanged. The table shows signed error for 80 equal feed segments.

| Grid pitch | Y offset | Claude volume and error | GPT volume and error |
|---|---:|---:|---:|
| 0.4 mm | 0 | 2,035.40 mm³ · −0.011% | 2,104.32 mm³ · +3.375% |
| 0.4 mm | 0.20 mm | 2,034.97 mm³ · −0.032% | 2,036.16 mm³ · +0.027% |
| 0.5 mm | 0 | 2,034.76 mm³ · −0.042% | 2,037.00 mm³ · +0.068% |
| 0.5 mm | 0.25 mm | 2,035.13 mm³ · −0.024% | 2,124.00 mm³ · +4.342% |

At zero offset, replacing the 80 segments with one long sweep produced the same volumes to numerical precision. All 12 trials removed zero additional volume on the return pass. Those results support the continuous sweep and repeat-cut logic in both implementations.

The weakness exposed in GPT is spatial. When a straight boundary passes exactly through a row of sample centres, treating zero as removed can count an entire extra row. A finer grid can therefore do worse at one particular alignment. Claude estimates partial occupancy at the surface and also uses a different grid origin. This experiment compares the combined implementations. It does not isolate those two design choices, establish accuracy for every geometry or imply that GPT’s tree volume is wrong by 4.34%.

**My first numerical change would be to add a fractional counter alongside GPT’s existing whole-cell count.** Keep both during validation. Test several grid offsets, diagonal paths, different depths and several radii before replacing the current counter. Changing the meshing algorithm alone would not correct the volume accumulator.

## 5. The event that disappeared from the CSV

I replayed Claude’s final `xmas_tree.h` and tool table with the delivered FMUs, a 0.4 mm grid and 20 ms communication. The 45,377 steps reproduced the saved 907.54 s, 239,874.322 mm³ removed, zero collision flags and one rapid-in-material flag.

| Reading | Result | Meaning |
|---|---:|---|
| Maximum single step | 134.35% | Raw modeled load at 534.68 s, displayed NC block 3603 |
| Maximum five-step mean | 79.12% | The 100 ms average used in Claude’s summary |
| Maximum in `telemetry.csv` | 119.52% | Every fifth sample retained, without averaging |
| Time above 100% | 0.22 s | Eleven 20 ms samples in the replay |

The load estimate uses removed volume per time, feed per tooth, a simplified chip-thickness factor, material constants and drive efficiency. It is useful for ranking events within the model. There is no measured spindle signal for calibration. GPT has no equivalent load calculation.

Claude’s `feedopt.py` smooths force and load over five samples, assigns peaks to source lines and lowers numeric feeds for overloaded blocks. The delivered program contains F151 at numbered block 1656. The earlier 394% peak and optimization history come from Claude’s report. I did not reconstruct that earlier program. The film graph also averages five **video samples** after time mapping. That window is generally different from the five **simulation steps** used in the summary.

### Was the tool really cutting at rapid speed?

The 20 ms step ending at **481.480 s** removed 8.9854 mm³ and ended on block 3169, a rapid vertical retract. The preceding block was still feeding sideways at depth. The host passes the end-of-step mode to the milling FMU for the entire sweep. The warning was missing from the decimated CSV.

I kept the same 20 ms history up to 481.440 s, then replayed the next 80 ms at 1 ms. The accumulated volumes at the start of the finer window matched. The mode switched on the sample ending at 481.479 s.

![Individual removal volumes in the flagged interval. The final two orange samples have rapid status.](event.png)

Of the approximately 8.985 mm³ removed during the original flagged interval, only **0.080 mm³** fell in the two finer samples tagged rapid. The fine replay produced no rapid warning. The FMU applies a threshold per step, so smaller steps can suppress the warning. There was still a small amount of residual removal.

I would classify this as a **feed-to-retract transition requiring review**. It is poor evidence that the whole 8.985 mm³ was cut at rapid speed. It is also insufficient evidence to clear the event unconditionally. I would log transitions explicitly, split communication at the change and integrate removal over each motion mode. Keep flagged samples even when ordinary telemetry is decimated.

## 6. Machine geometry, collision coverage and rendering

### Two different machines can make the same relative motion

Claude models table X, ram Y and knee Z. GPT moves the table in X and Y, its saddle in Y and its head in Z, with a fixed knee. Both can position the tool relative to the blank. Their housing, hose and fixture clearances do not transfer. Claude’s vise grips along X. GPT’s jaws sit at the two Y ends. The source footage alone cannot settle the real machine’s kinematic arrangement.

Claude’s `cncsim/machine.py` creates articulated links with joints, manual swivel, doors, console and descriptions of FMU-to-drive connections. Existing NVIDIA validation records show passes for general, geometry, physics and two prop profiles. The process report records a failed robot profile. The GPT stage has tagged kinematic bodies, selected collision meshes and asset references. Its checks do not establish equivalent SimReady profile compliance.

| Question | Stronger evidence | Remaining gap |
|---|---|---|
| Do doors, console, swivel, hoses and cable clear the modeled links? | Claude’s Warp edge/face queries at selected poses and dedicated hose and cable tests | Finite pose sampling can miss intervening contact. Edge crossing alone can miss containment. |
| Does this exact program clear the modeled fixture and housing throughout its sweep? | GPT’s 10,222 pose keys, 16,641 cross-group comparisons, stock bounds and explicit seat/guide checks | Uses conservative envelopes, omits self-tests within rigid groups and only covers the specified motion. |
| Can the running milling model detect a shank or holder striking remaining stock? | Claude samples rings above the cutting portion and reports stationary cutting and rapid events | Checks discrete locations at the current pose. The modeled vise is not part of this stock field. |
| Can a reviewer inspect the closest vertical margins? | GPT documents 29 mm holder-to-original-blank, 50.5 mm holder-to-jaws and 2.5 mm cutter-tip-to-jaws | Those numbers apply only to GPT’s reconstructed fixture. They are not measurements on the physical machine. |

I would combine Claude’s geometry-specific tests with GPT’s swept bounds. The former can resolve actual shapes, while the latter can exclude whole intervals of motion. Passing a USD validator answers a third question about the structure of the asset.

### A defect I found in my own output

Claude’s `tests/test_tools.py` checks both flute handedness and clockwise M3 viewed from above. Its `cncsim/scene.py` uses negative rotation about +Z. In GPT, `drive.py` accumulates positive rpm × 6 × seconds and `chunks.py` writes that phase to `rotateZ`.

I checked the exported GPT stage. All 5,630 sampled angles match the positive phase modulo 360°. The three flutes twist approximately +117° going upward, consistent with a right-handed helix. The **authored spindle rotation sign** disagrees with the M3 convention. Video sampling can also make a rotating cutter appear to reverse, so the finding is based on the keys and code rather than the movie.

The rotationally symmetric cutting envelope explains why the finished part still passed the previous checks. I would correct the animation sign and add a slow-speed direction test before the next render. I left the submitted models unchanged. Claude also has a remaining sign inconsistency. Its controller publishes an increasing angle, while the scene recomputes a negative one. A consumer using the raw controller angle needs an explicit convention.

### Same playback time, different information

The following frames were extracted from the standard comparison MP4s around 150.82 seconds. They compare presentation and inferred operation timing. They are not a pixel-based accuracy test.

**Claude** shows the machine, tool, active program and modeled load.

![Claude comparison video at 150.82 seconds](claude-frame.jpg)

**GPT** shows the machine, tool, two clocks, XYZ and remaining stock.

![GPT comparison video at 150.82 seconds](gpt-frame.jpg)

Both use NVIDIA ovrtx and piecewise time mapping. Claude’s `make_video.py` uses 13 timing knots, operation markers and a controller-only dry run. Its overview renders every second frame and its chunked jobs can resume. GPT uses 36 program-to-frame anchors and renders both cameras for every frame. The final standard films are 5,628 and 5,630 frames respectively at the same nominal 29.97 fps. Neither anchor count nor output duration establishes true tool tracking.

For an engineering review, I would keep the top-down stock and both clocks, add Claude’s active block readout and show any load trace with its averaging interval and model assumptions.

## 7. What I would carry forward

| Priority | Change | Acceptance check |
|---|---|---|
| 1 | Agree on the blank, datum, tool table, fixture and intended contour before comparing engines. | Both implementations cut one common drawing and an independent reviewer measures the same sections. |
| 2 | Split the controller-to-mill transfer at feed/rapid changes and important path vertices. | The 481.48 s case has separately attributable removal before and after the change, with event records at full resolution. |
| 3 | Add fractional occupancy and grid-offset tests to GPT. Retain Claude’s analytical slot and hole tests. | Report worst error over several alignments, pitches and orientations. Include the half-cell case that exposed the issue. |
| 4 | Reconcile the signed spindle angle across FMU, USD and renderer. | A slow M3 test agrees at all three interfaces. M4 is explicitly supported or rejected. |
| 5 | Combine continuous travel bounds with mesh and fixture tests. | Deliberately reintroduce a housing overlap, a reversed spindle and a holder strike. Each must fail the intended test. |
| 6 | Obtain an actual NC trace, fixture measurements and a part scan. | Compare both models to the same external evidence before drawing conclusions about the original machine or its load. |

**The main lesson** is that the tests should be independent of the assumptions under examination. GPT’s volume trace agreed perfectly with its own cell counts, but the offset slot exposed a numerical weakness. Claude’s overall report correctly counted a rapid event, but the full-rate replay changed its interpretation. Both projects made recognizable trees, yet the section overlay revealed how much of the geometry remained uncertain.

## 8. Evidence and reproduction guide

| Topic | Claude sources | GPT sources |
|---|---|---|
| Interpreter and planning | `fmu/controller/klartext.h`, `fmu/controller/controller.cpp` | `simulate.py`, `model.cpp` |
| FMU packaging and coupling | `fmu/build_fmus.py`, `fmu/common/fmi2_model.h`, `cncsim/cosim.py` | `build.py`, `drive.py`, `simulate.py` |
| Removal and meshing | `fmu/milling/milling.cpp`, `cncsim/stock.py`, `cncsim/usdout.py` | `model.cpp`, `chunks.py`, `simulate.py` |
| Program and tooling | `programs/cam_xmas_tree.py`, `programs/xmas_tree.h`, `programs/tools.json`, `cncsim/feedopt.py` | `contour.py`, `Fir.H`, `sync.json` |
| Assembly and replay | `cncsim/machine.py`, `cncsim/scene.py`, `run_simulation.py`, `make_video.py` | `mechanics.py`, `fit.py`, `lens.py`, `film.py`, `compose.py` |
| Checks | `tests/test_fmus.py`, `tests/test_tools.py`, `tests/test_clearance.py`, `out/validation/` | `audit.py`, `clearance.py`, `verify.py`, `moviecheck.py` |

The figures and evidence files are bundled with this report. Each test script uses the existing project tree and installed Python dependencies. The original model binaries and films are separate. To reproduce the experiments, place the scripts in `gpt/comparison` beside `gpt/independent` with `claude` at the same level as `gpt`. Run from `gpt/independent` using the existing Windows x64 Python environment. The test scripts print JSON except the measurement and plotting scripts, which write files in the comparison directory.

| Script | Saved result | Scope |
|---|---|---|
| `measure_outputs.py` | [Mesh, archive and spindle measurements](measurements.json) | Reads the two USD parts, the GPT animation, four FMUs and the exported CSV. Also generates the section figure. |
| `corner_test.py` | [Controller comparison](corner-results.json) | Includes the exact common NC program and nearby sampled positions. |
| `slot_test.py` | [Twelve direct milling trials](slot-results.json) | Compares the two milling functions with the controller bypassed. |
| `trace_run.py` | [Full-run summary and event excerpt](replay.json) | Runs Claude’s final program at 20 ms without rendering or mesh streaming. |
| `transition.py` and `plot_event.py` | [Fine replay](transition.json) | Replays the lead-in and refines the transition window. The plot uses the saved JSON. |

The film frames contain reference footage from [CNCAkademy’s source video](https://www.youtube.com/watch?v=V4EFKOj-EkM). The comparison excludes the separately produced holiday ending.

