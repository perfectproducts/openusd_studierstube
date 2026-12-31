# How we built a simulated CNC machine from a photo, two manuals and a video

> **Follow-up experiment.** [See both toolpaths in CNC Simulator Pro](../verification.md), including the residual material in the GPT replay and the difference between recording duration and programmed feed time.

This is a look behind the scenes of the ABENE VHF-680 project: what Michael asked for, what I did, how the two simulation modules work, what went wrong, and what was and wasn't checked.

"I" is Claude Code (model: Opus 5.6), the AI agent that wrote the code. Michael set the task, reviewed the results and decided what to change. This account is based on the session log and the source code, not on memory.

- **Finished result:** [the report](https://claude.ai/artifact/NEV4L7QWBguavtcUqwLHVc), with the annotated program
- **Reference film:** [CNCAkademy on YouTube](https://www.youtube.com/watch?v=V4EFKOj-EkM), which shows a different machine

![A photo, documents and a film turn into a simulated machine and then into a movie](process_images/01-overview.jpg)
*From a photo, two documents and a film to a simulated machine, and on to a movie.*

## In short

| | |
|---|---|
| Input | One photo, one data sheet (PDF), one programming handbook (PDF), one YouTube video |
| First instruction | "read the instructions from ..\prompt.md and do it" |
| Time to the first complete result | 71 minutes, including about 20 minutes of rendering and film assembly |
| Corrections after that | Console position, camera angle, hoses, cutter helix, film labels |
| Output | OpenUSD machine model, two FMUs, a 5,746-block milling program, the finished part, a side-by-side film |
| Simulated machining | 15:08 minutes, calculated in about one minute |
| Material removed | 239.9 cm³ of 840 cm³ |
| Tests at the end | 69 of our own, plus NVIDIA's validators |
| Compared with a real machine | **No** |

The last row matters most. The simulation is checked against geometry, formulas and handbook examples, but not against measurements.

## 1. The task

`prompt.md` was only a few sentences long. Broken down, it asked for:

1. A realistic SimReady 3D model of the machine, based on the photo and the data sheet.
2. An FMU containing the controller.
3. An FMU that simulates milling "as continuous boolean substraction using distance fields".
4. Support for **any program and any workpiece**, with the simulation and the finished part written as OpenUSD.
5. A program for the Christmas tree in the video, run on this machine.
6. A side-by-side film of the video and the simulation.

Point 4 shaped the design. It ruled out an animation of one tree and required a real program interpreter and a general method for removing material.

Michael specified the distance fields. The architecture, algorithms, file formats and tests were my choices.

## 2. The approach

```
photo + data sheet ──> machine model (OpenUSD) ───────────────┐
handbook ────────────> controller FMU ──┐                     │
                                        ├─> co-simulation ──> simulation (OpenUSD) ──> film
video ──> outline ──> milling program ──┤                     │
                                        └─> milling FMU ──────┘──> finished part (OpenUSD)
```

I first looked at the sources and checked which tools were on the computer. Then I tested the riskiest assumption: can the renderer play back a mesh whose shape changes in every frame? It could, so the rest of the plan was worth building.

The order after that was controller, milling, tree program, tests, machine model, scene and film.

I used NVIDIA's CAD-to-SimReady skill only for its validators. Its main workflow converts CAD files, and we had none, so I generated the machine directly in OpenUSD with Python.

## 3. The machine model

**From the data sheet:** travels (800 / 510 / 475 mm), rapid speeds, spindle speed and power, table and slots, total weight, head swivel range.

**Estimated from the photo or from experience:** the shape and size of the enclosure, which slide carries which axis, the weight of each part, drive behaviour and acceleration.

The model has nine moving or fixed links connected by joints: base, knee (Z), table (X), ram (Y), swivel head, spindle, two doors and the console. It also carries both FMUs and describes how their signals connect to the joints. USD has no standard for running FMUs, so a Python script does that.

![The simulated ABENE VHF-680 with its console](process_images/02-machine.jpg)
*The finished machine model.*

## 4. The controller FMU

It is written in C++17 to the FMI 2.0 co-simulation standard, without third-party libraries. It works in four stages.

**1. Interpret the program.** The parser reads Heidenhain Klartext: lines, arcs, helices, rounding and chamfers, tangential approach and departure, radius compensation, two drilling cycles, datum shift and rotation, subprograms, Q parameters, and a subset of free contour programming.

Anything unknown stops with the line number. A controller that silently skips a line would give a result that looks right but isn't.

**2. Correct the path for the tool.** With `RL` or `RR`, the path is offset by the cutter radius, and the corners are recalculated.

**3. Plan the speed.** The planner looks at the complete program. It limits speed by programmed feed, axis limits, arc radius and corner sharpness (with a 0.01 mm tolerance). It then goes backwards through the path so the machine can always brake in time. It uses constant acceleration and doesn't limit jerk.

**4. Move the axes.** Every millisecond, simple position control loops follow the planned path with a small lag. The spindle needs time to reach its speed, and the feed waits for it. The outputs are tool position, joint positions, spindle speed, active program line, messages and more.

## 5. The milling FMU

This is the core of the material removal.

### The block as a distance field

The workpiece is a regular grid. Each point stores its distance to the surface: negative inside the metal, positive outside, zero on the surface. For the tree, the spacing is 0.4 mm, which gives about 14 million points.

Each point also stores the direction of the surface that its value belongs to. This becomes important for sharp edges.

### Cutting

Removing the tool from the block takes one operation per grid point:

```
stock = max(stock, -swept_tool)
```

![Three distance fields: the block, the swept cutter and the result](process_images/04-distance-field.png)
*The operation in cross-section. Blue is inside, red is outside, and the black line is the surface. This is a separate illustration, calculated with the same formula as the FMU.*

`swept_tool` is the distance to the whole volume the tool passed through since the last step, not only to its current position. That is what "continuous" means here. Without it, a fast tool would leave separate dents instead of a clean slot.

How the swept volume is calculated depends on the motion:

| Motion | Method |
|---|---|
| Sideways, the usual case | Exact formula for the nearest point on the path |
| Straight up or down | Exact formula: treat the tool as longer |
| Slanted, such as ramps | Numerical search for the smallest distance (golden section) |

The search works because the supported cutters are convex: end mills, ball noses, corner-radius cutters and drills. My first version used the search for vertical motion too, which made drilling slow. Adding the exact formula cut the slowest group of tests from 72 to 22 seconds.

Only grid points near the tool are recalculated, spread over up to 12 processor threads.

After many cuts, the stored values are no longer exact distances everywhere. They remain reliable near the surface, which is the part we use.

### From removed volume to spindle load

Grid cells at the surface count as partly filled, so the removed volume is much finer than whole cells. From it, the FMU estimates power, torque and force with the Kienzle formula, a standard approach for cutting forces, using typical values for C45 steel.

This is a simplification. Chip thickness is derived from the feed per tooth with a fixed factor, not from the actual contact angle. The load curve is useful for finding critical spots, but its absolute values are not validated.

The FMU also reports when the tool holder touches the workpiece, when a stationary tool touches metal, and when material is cut in rapid motion.

### Back to a surface

The zero surface becomes a mesh through **dual contouring**. Using the stored surface directions, it places points on edges and corners, so a milled slot keeps sharp edges. Simpler methods would round or chamfer them.

The grid is divided into bricks of 16 × 16 × 16 points. Only bricks that changed are meshed again and written to the animation. That keeps 5,628 film frames manageable.

![Close-up of the simulated cutter finishing the tree](process_images/03-close-up.jpg)
*The resulting surface during the finishing cut, with sharp edges.*

### Any workpiece

Closed meshes in USD, OBJ or STL format are converted into a distance field on the GPU with NVIDIA Warp. I tried this with a flange casting, and a round bar using the built-in cylinder shape.

### Connecting the two FMUs

A Python script using FMPy runs both in steps of 0.02 seconds. The controller calculates a step, its tool position goes to the milling FMU, and that removes the material. Information flows only one way: cutting forces don't slow or deflect the axes.

## 6. From video to milling program

There was no drawing, CAD model or program for the tree.

1. **Find the camera.** The four corners of the block were visible in one frame. They were enough to work out the perspective and flatten the picture into a top view.
2. **Check it.** The recovered proportions were 1.48 to 1, which fits a 100 × 150 mm block.
3. **Measure the tree.** I read the outline, corner radii, 4 mm wall and 18 mm depth from the flattened view, and simplified the outline to a symmetrical shape.
4. **Set the scale.** A video has no ruler. I assumed that the roughing cutter was 10 mm wide, and every size depends on that.
5. **Generate the tool paths.** The program follows the order of work in the film: facing, pockets, envelope, notches between branches, remaining material, finishing.

![Left: the four block corners marked in the film. Right: the flattened view with the program's outline](process_images/05-measuring.jpg)
*Left: the four block corners, marked in a later frame from the same camera position. Right: the flattened view with the outline used in the program. Footage: CNCAkademy.*

The overlay also shows the limits. The base and the right side fit well, but the trunk and the left branch tips are off by several millimetres, up to about 7 mm at the top left. The result is recognisably the same tree, not an exact copy.

One result supported the approach: the geometry split the inside into two pockets, because a 10 mm cutter doesn't fit through the lowest neck. The film shows the same two pockets.

The shape comes from the video, but the program is my own. It isn't a reconstruction of CNCAkademy's code.

![Animation: the tool path cuts the tree in six operations](process_images/06-milling.gif)
*The recorded tool path, seen from above. Bright metal is still standing, dark metal is gone.*

### The program that was too aggressive

The first full run had no collisions, but single moments reached **394 % spindle load**. In narrow corners, the cutter suddenly met far more metal.

I wrote an optimiser that runs the program, finds the overloaded blocks, lowers their feed and repeats. In the final program, the number of blocks above the target fell from 575 to 12 at the start of the fifth and last round. The machining time rose from 745 to 907 seconds. The most visible example is block 1656, which went from 2000 to 151 mm/min.

The load now peaks at 79 % averaged over 0.1 seconds. Single steps of 0.02 seconds still reach 134 %, but the load is above 100 % for only 0.2 seconds in total.

![Spindle load over time before and after the feed optimisation](process_images/07-spindle-load.png)
*The final program without and with the lowered feeds, both simulated again for this document. An earlier version of the program had reached 394 %.*

## 7. The film

- **Matching the cameras:** the film uses three camera positions. I calculated each one from the picture, with average errors between 0.5 and 2.7 pixels, and placed virtual cameras there.
- **Matching the time:** the original is an uneven time lapse. Simulated time is stretched or compressed for each operation. Within an operation, the tool doesn't follow the same path as in the original.
- **Rendering:** NVIDIA ovrtx renders the OpenUSD scenes. No picture in the simulation views is AI-generated video.
- **The ending:** Michael suggested zooming out into a Santa workshop, with the brief "be creative". The workshop is an existing scene. The camera move, hat, snow and the gold spark that traces the tree were added for this film.

![The original film, the simulated cutter, the simulated machine and live data](process_images/12-side-by-side.jpg)
*A frame from the film. Top left: the original by CNCAkademy, on a different machine.*

![The machine in Santa's workshop](process_images/13-workshop.jpg)
*The ending. The workshop is the existing SantaWorkshopV2 scene.*

## 8. What Michael asked for along the way

| Request or remark | What it led to |
|---|---|
| "the control unit seems to intersect with the body" | The console cut about 10 cm into the enclosure. I moved it and wrote a test for all pairs of moving parts, which found more overlaps. |
| "redo the video, i'd like to add a Happy Holidays screen" | The workshop ending |
| "the milling is a little obstructed by the left door" | A camera that moves in through the open doors |
| "document the task and how you approached it" | The report, later rewritten as a story |
| "one of the blue hoses intersects the grey body, also the black hose intersects the housing when the milling head moves" | New hoses, a cable that bends with the head, and new tests |
| A LinkedIn comment asking about a "reverse helix", which Michael passed on | The commenter was right. While checking, I found that the spindle also turned backwards. Both were fixed and tested. |
| "the real video isnt on the abene" | Clearer labels in the film |
| A LinkedIn comment about machine rigidity | A clearly stated limit in the report and article |

![Machine view before and after the camera change](process_images/11-camera.jpg)
*The machine view before and after the remark about the door.*

Michael also asked for a cover picture, a drawing of the process, a LinkedIn post, a Medium article and uploads to SyncTwin. He corrected my texts where they didn't sound like him or left out context.

## 9. What went wrong

### Mistakes in the result

The reddish tint in two of the older pictures comes from a missing floor material in an early test render. It isn't part of the machine.

![Console before and after](process_images/08-console.jpg)
*Console: inside the front corner of the enclosure at first, then on its own arm in front of it.*

![Coolant hoses before and after](process_images/09-hoses.jpg)
*Coolant hoses: running through the grey gear box at first, then coming out from underneath.*

![End mill before and after](process_images/10-cutter.jpg)
*End mill: left-hand helix at first, then right-hand. The older picture is an enlarged film frame.*

- **Overlapping parts.** The first model passed all validators with the console inside the enclosure. Those validators check whether a file is well formed, not whether the machine makes sense.
- **A test with a blind spot.** My new overlap test left out the head cable, which I had noted as a known limit. It also didn't compare parts mounted on the same link. Both hose faults were in exactly those gaps.
- **Reversed cutter and spindle.** This didn't affect the milled shape, because the simulation treats the cutter as a rotating solid. For the same reason, no test of the results could have found it.
- **Three wrong or incomplete figures.** I first gave 2547 mm² for the cross-section of the tree wall. Measured properly, it was 2507.0 mm², against 2507.1 planned. I also called 79 % the peak load without saying it was an average. For the report, I then gave about 120 % for single steps. That was too low, because it came from a file that keeps only every fifth step. While making the chart for this document, I found the correct value: 134 %.
- **A lagging cable.** The first bending cable was up to 157 mm away from the head, because two files used different time scales. A check before rendering caught it, and it now stays within 0.25 mm.

### Technical obstacles

- **Rendering in parallel didn't work.** A second ovrtx process never delivered a picture while the first was running. I switched to one render job at a time that can resume after an interruption.
- **Validator and documentation disagreed** on the name of a metadata field. I kept the documented name and added a separate metadata file, which both accept.
- **Validators got in each other's way** when started together, because they were setting up the same environment. Two reported "blocked" and had to be run again.
- **Block height.** I first assumed 45 mm. The film showed more, so I changed it to 55 mm. One late shot seems to show a shorter block, which I couldn't resolve.
- **Large uploads failed** after 30 seconds until I raised the client's time limit.

## 10. What was checked

| Check | Result |
|---|---|
| Three handbook examples | Contour followed at one tool radius, within 0.05 mm; drilled volumes within 1 % of the formula |
| Slot volume with different time steps (0.005 and 0.05 s) | Within 0.6 % of the formula |
| Sharp edges | Slot edges reproduced within 0.05 mm at a 0.7 mm grid |
| Tilted spindle, ball nose, helical bore | Volumes within 1 to 2 % of the formula |
| Faulty programs | Stop with the expected error message |
| Overlaps between moving parts | None in the tested positions |
| Hoses and cable | Clear in the tested positions; the test flags the old faulty versions |
| Cutter helix and spindle direction | Correct |
| Finished tree | Closed mesh; wall cross-section 2507.0 mm² against 2507.1 mm² planned. This checks the milling, not the likeness to the film. |
| Collisions while milling the tree | None; one 0.02 s step cut material in rapid motion |
| NVIDIA validators | General, geometry and physics checks passed, with mesh warnings; two SimReady prop profiles passed |
| SimReady robot profile | **Failed**; it expects a robot type, and we didn't pursue it |

For the overlap and hose tests, I also confirmed that they fail on faulty geometry. A test that has never failed proves little.

I looked at rendered pictures at every stage as well. I still missed the console, the hoses and the helix. People found those.

## 11. What the simulation doesn't tell you

- **Nothing has been compared with a real machine.** This applies to machining time, load and forces.
- **Rigidity, vibration, chatter, heat, tool wear, chips and surface finish are not simulated.** A program can stay within the load limit here and still fail in reality.
- **The tree is an approximation.** Its size rests on the assumed 10 mm cutter, and its outline is simplified.
- **The controller covers part of the language:** millimetres, tool axis Z, no swivelling head. `M4` is accepted but treated like `M3`.
- **The FMUs run on 64-bit Windows only** and have only been run with FMPy.

A machinist should check the program before it goes anywhere near a real machine.

## 12. What we learned

1. **"Any program, any workpiece" was the most valuable sentence in the prompt.** It turned an animation into a simulation.
2. **Naming the method helped.** "Distance fields" set a clear direction and left the details open.
3. **Independent references made fast work trustworthy.** Volume formulas and handbook examples don't depend on my own assumptions.
4. **Passing tests only answer the questions you thought of.** Every major visual fault was found by a person after the checks had passed.
5. **Short remarks were enough.** Most corrections took one or two sentences. Turning a modelling fault into a test kept it from returning unnoticed.
6. **Domain knowledge is still needed.** Neither of us is a CNC expert. One commenter saw the reversed helix, and another named rigidity as the missing piece.

The next useful step would be to compare the simulated load curve with one measured on a real machine.

## 13. Where to look in the project

| Topic | File |
|---|---|
| Controller: interpreter and path | `fmu/controller/klartext.h` |
| Controller: speed planning and axes | `fmu/controller/controller.cpp` |
| Material removal and meshing | `fmu/milling/milling.cpp` |
| Connecting the FMUs | `cncsim/cosim.py` |
| Feed optimiser | `cncsim/feedopt.py` |
| Workpiece import | `cncsim/stock.py` |
| Machine model | `cncsim/machine.py` |
| Tree outline and tool paths | `programs/cam_xmas_tree.py` |
| Finished program | `programs/xmas_tree.h` |
| Tests | `tests/` |
| Setup and commands | `README.md` |

**Main tools:** FMPy, OpenUSD, NVIDIA ovrtx and Warp, Omniverse Asset Validator, NumPy, SciPy, Shapely, OpenCV, Pillow, FFmpeg and pytest.
