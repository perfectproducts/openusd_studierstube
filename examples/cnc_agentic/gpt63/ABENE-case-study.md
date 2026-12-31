# From a YouTube milling video to a working CNC simulation

> **Follow-up experiment.** [See both toolpaths in CNC Simulator Pro](../verification.md), including the residual material in the GPT replay and the difference between recording duration and programmed feed time.

**ABENE VHF-680 CNC · Project history and engineering case study**

The project began with a short instruction to read a file. Inside that file was a much harder question. Could we watch a mill cut a Christmas tree from metal, reconstruct a plausible machining program, and demonstrate that following the program actually produced the part?

The most useful test came when the first independent simulation left **21 isolated patches of metal**. The intended tree looked fine in the drawing. The cutter had simply missed those areas. We changed the passes, ran the simulation again and inspected what remained. That distinction between a drawing, a path and the material left by the path shaped the project.

The final deliverables are a replayable 3D machine, two executable simulation models, a Heidenhain-style program, a separate watertight workpiece and a synchronized comparison video. An external reviewer can inspect how each result was produced. **This is a reconstruction for simulation.** The original factory program and measured part geometry were unavailable.

![A frame from the comparison with the source at upper left, RTX at upper right, full machine below and the simulated stock at lower right](Comparison.jpg)

*Frame 4,520, about 2 minutes 31 seconds into the video. The tool is traversing the front edge. The two clocks show how much machining time the source edit compresses.*

## 1. What the user supplied and what we could infer

The first request was to read `prompt.md` and work in the `gpt` project directory. The file specified an OpenUSD machine, two Functional Mock-up Units (FMUs), distance-field subtraction, a Christmas tree program, a simulated result and a side-by-side video. Later requests made the success criteria more concrete. The viewer needed to see the tool, the stock changing under it and the entire machine moving at the same time.

| Input | What it contributed | What remained uncertain |
|---|---|---|
| `abene_org.png` | Cabinet proportions, windows, head, pendant, controls and overall appearance | Internal castings, mounting points and hidden clearances |
| `ABENE VHF-680 CNC.pdf` | Machine identity, 900 × 500 mm table, travel and speed limits | Exact dimensions of the filmed fixture and tools |
| `375_738-15.pdf`, especially section 10.6 | Examples of numbered Heidenhain conversational blocks and program structure | Which blocks the operator originally ran |
| [YouTube reference](https://www.youtube.com/watch?v=V4EFKOj-EkM) | Operation order, camera angles, visible cutter and holder movement, tree outline and relative timing | Depth under the tool, hidden passes, absolute scale, feeds and elapsed time across edits |

There were no machine CAD files, surveyed camera positions, axis logs, original NC program or inspection measurements. The specification constrained the machine. The video constrained what the result should look like. Several different toolpaths could satisfy those observations.

### A change in the permitted sources

An earlier draft drew on information from another implementation in a Claude folder. The user first excluded artifacts from that folder and then explicitly excluded knowledge obtained there. We discarded that draft, kept the original GPT machine and FMU sources that predated that input, retrieved the video directly again and repeated the measurements and program reconstruction in `gpt/independent`.

This history matters to someone reviewing the work. The final package documents the independent build. Its checksums establish which files were delivered. They cannot establish the provenance of every idea or recover every earlier draft.

## 2. Turning edited footage into a machining hypothesis

### Establishing a frame of reference

We decoded a silent 1280 × 720 stream with 5,630 frames at 30000/1001 frames per second. Contact sheets and individual frames helped distinguish actual machine motion from camera changes and dissolves. A change in screen position can come from the tool, table, camera or edit.

We assumed a **110 × 150 × 26 mm blank**. The centre of its top surface became the work origin. Positive Z points upward. A cut at Z −19 mm therefore reaches 19 mm below the original top. The assumed size supplied a scale for interpreting pixels. It was never independently measured.

For the main view we identified four stock corners in frame 1,650 and mapped the top plane to a 550 × 750 pixel rectangle. That gives five rectified pixels per assumed millimetre. Combining multiple frames with a median reduced obstruction by the moving holder. The resulting image exposed the thin perimeter, three tiers, open trunk and long slot in the foot.

This perspective correction only holds on the chosen plane. Shiny walls reflect the enclosure, and features below that plane shift with depth. We used the image to estimate the outline and treated the floor depth as a separate assumption.

![Green contour of the simulated workpiece over the rectified video image](Overlay.png)

*The slotted foot agrees closely. The offset at the crown and several branch tips is visible. This image is the appropriate comparison for judging resemblance to the footage.*

### What we actually tracked

The orange collar provided a recognizable feature during finishing. `track.py` isolated orange pixels, selected connected regions and logged their image positions and areas in `collar.csv`. Reflections, occlusion and dissolves occasionally produced false detections. The track helped identify the order and direction of the passes. It did not supply XYZ coordinates.

The review changed the finishing sequence. The inside contour came first, then the outside contour and front edge, followed by another inside pass. Earlier roughing required more inference. We used geometric offsets to generate paths that could physically reach the estimated shape.

### Matching three camera views

For the opening and middle views, `lens.py` paired the assumed blank corners with pixel coordinates. For the last view it used seven features on the emerging tree. OpenCV solved for camera pose while a numerical search varied focal length to reduce image projection error. The close camera was attached to the stock coordinate system. A second camera stayed fixed outside the machine.

The reconstructed close view changes at frames 390 and 4,611 and includes a short zoom during finishing. The middle fit reached the lower end of the chosen focal-length search interval. That is a warning that pose and focal length were only loosely constrained. The wide view is an additional explanatory view.

## 3. Building the machine and the program

The OpenUSD model uses metres and a vertical Z axis. The program and machining model use millimetres. Keeping conversion at the scene boundary made it possible to compare program coordinates with the animation directly.

The machine includes a fixed frame and knee, a saddle that moves in Y, a table carrying the vise and stock, a head with the spindle and tool, and the operator station. Materials, semantic labels, kinematic rigid bodies and selected collision shapes accompany the geometry. The model has SimReady-style features without formal NVIDIA certification.

A programmed move is expressed relative to the workpiece. For this machine representation, a command to move the tool 20 mm to the right relative to the blank moves the table 20 mm left in the world. The head supplies Z. These are the translations used in the animation, in metres.

```text
table     = (−X / 1000, −Y / 1000, 0.900)
saddle    = (0,         −Y / 1000, 0.7455)
tool tip  = (0,          0,        0.960 + Z / 1000)
```

### Generating the tree

`contour.py` defines one side of the tree and mirrors it. Polygon offsets round the corners, create an approximately 4 mm wall and smooth the inner regions for cutter access. Subtracting the inner polygon from the outer one gives a target for inspection. The target does not directly set the stock geometry.

The generator creates cutter-centre paths. It offsets outside and inside contours in opposite directions and uses `R0` in the NC blocks because the geometry already accounts for tool radius. Repeated inward offsets clear broader regions. Narrow areas require extra paths.

| Simulated tool | Purpose | Important detail |
|---|---|---|
| T1, 42 mm diameter | Face the blank | Overlapping traverses establish Z −1 mm |
| T2, 6 mm diameter | Open the pocket, clear the perimeter and reach between the branches | Main levels at −7, −13 and −19 mm, plus an initial full-depth entry and local cleanup |
| T3, 5 mm diameter | Finish the inside, outside and slot | A final repeat follows the inner contour at −19 mm |

The top of the finished wall is at −1 mm and the surrounding floor at −19 mm. The resulting relief is **18 mm**. The bottom is at −26 mm, leaving **7 mm of base**. These dimensions describe a raised tree attached to a plate.

The generated `Fir.H` contains 4,762 numbered lines. Declarations, spindle commands and moves that do not change position explain why the controller executes 4,628 nonzero linear moves. The program is an input to this simulator. Its tool definitions, direct plunges, feeds and fixture assumptions have not been qualified for a physical machine.

## 4. How the two FMUs work together

An FMU is a packaged simulation component with a defined interface. Here the two components divide the problem into motion and geometry. This lets a reviewer ask separately whether the controller reached a point and whether sweeping the tool to that point removed the expected material.

```text
Fir.H → Python parser and scheduler → Controller.fmu → current XYZ
                                     radius and enable ↘    ↓
                                                       Milling.fmu
                                                            ↓
                                    remaining stock grid + removed volume
                                                            ↓
                                      OpenUSD meshes → RTX → comparison
```

### Building the components

`build.py` compiles `model.cpp` twice using the Visual Studio C++ compiler. The second build defines `MILL` to select the milling implementation. The script generates an FMI 2.0 co-simulation model description for each component, declares inputs, outputs and parameters, packages the XML and Windows x64 DLL together and runs FMPy's FMU validator.

| Component | Inputs and parameters | State or outputs |
|---|---|---|
| `Controller.fmu` | Target X, Y, Z and feed in mm/min | Current X, Y, Z and remaining travel to the target |
| `Milling.fmu` | Current tool position, cutting enable, radius, blank dimensions and grid pitch | Previous position, accumulated volume removed and an internal field of stock samples |

The scalar exchange uses FMI. A project-specific C function called `grid()` also exposes the milling model's internal float array to Python. This avoids transferring millions of scalar variables on each step. An external FMI host needs a compatible adapter to obtain the same mesh data. A generic OpenUSD viewer simply plays the recorded results. The USD references the two FMUs and the NC file as companion assets.

### Who reads the program?

The Python host in `simulate.py` reads the supported Heidenhain-style blocks. It maintains tool, feed, spindle and coordinate state, resolves absolute and incremental moves and handles a limited form of label repetition. It applies the modeled per-axis speed limits of 6,000, 6,000 and 4,000 mm/min. A diagonal path must satisfy all three limits.

The controller receives numerical targets. It starts at (0, 0, 8) mm. For remaining distance `d`, feed `F` and a time step `dt` in seconds, it advances a fraction `min(1, F × dt / (60 × d))` toward the target. It stops at the endpoint without overshooting. The model checks travel limits but omits acceleration, vibration, backlash and servo dynamics.

`drive.py` advances both components to the next program endpoint or required video sample, whichever comes first. If several short blocks fit between two frames, each is processed in sequence. The host checks that every completed block reaches its target. The milling model receives the resulting position, the active radius and an enable flag derived from spindle state. It updates its remembered position even when cutting is disabled.

The coupling is one-way. The cutter changes the stock. Cutting forces do not slow the controller. Spindle rpm drives the displayed rotation and the on/off state. Individual teeth and chip formation are outside this model.

## 5. How a moving tool removes material

### Representing the blank

The milling model samples a three-dimensional field on a 0.5 mm grid. The blank contains 220 × 300 × 52 interior cells. Two extra cells on each side provide space around the surface, giving an allocated array of 224 × 304 × 56 samples. Each occupied cell accounts for 0.125 mm³ of material.

A negative field value means the sample is inside the metal. Zero marks a boundary and a positive value means empty space. The starting field uses the maximum of the signed distances to the box faces. This gives the needed sign and boundary. Its magnitude is only an approximation to Euclidean distance near corners and after repeated Boolean operations.

### Why the model sweeps the entire move

Imagine a 6 mm end mill travelling 20 mm between two sampled positions at a constant depth. Cutting only at the two endpoints would leave metal in the middle. Sweeping the radius along the segment produces a continuous slot with rounded ends. A coarse video sampling rate can then change how smoothly the action looks without skipping the intervening cut.

For each move, the milling FMU restricts work to nearby XY columns. It projects each column onto the finite tool-centre segment and computes its lateral distance from the swept centreline. For a vertical plunge, the lowest tip position determines the cut. For a sloping move, the model finds the interval during which the cutter disk covers that column and selects the lowest tip within that interval.

The implementation uses a vertical, flat-ended cutter extending upward from the tip. Let `r` be its radius, `ρ` the XY distance to the segment, `z` the sample height and `zTip` the lowest applicable tool height. The update in `model.cpp` can be written as follows.

```text
radial margin   = r − ρ
vertical margin = z − zTip
cut contribution = min(radial margin, vertical margin)
new field        = max(old field, cut contribution)
```

Both margins must be nonnegative for a sample to be inside the swept tool. Taking the maximum prevents previously removed material from growing back. The volume counter increases only when a sample crosses from negative to nonnegative.

**Worked example.** With a 3 mm radius at Z −19 mm, a sample 2 mm from the centreline at Z −10 mm has margins of 1 mm and 9 mm. Its cut contribution is +1 mm. If the sample was solid, the model removes it and adds 0.125 mm³ to the counter. At Z −20 mm, the vertical margin is −1 mm. That sample stays solid. Repeating the same pass does not count the first sample twice.

The model sweeps continuously along each linear segment but samples space on a finite grid. Very thin features can disappear between samples. A holder is also more complicated than an upward extrusion of the cutter. We checked the physical envelope of the modeled holder separately.

### From grid to visible metal

Marching cubes extracts a triangle surface where the field crosses zero. Rebuilding the full surface at every video frame would repeat substantial work. `chunks.py` partitions the stock into 192 tiles, checks the region affected by the tool and records mesh changes only where needed. Adjacent tiles share boundary samples. Previous point positions are held close to the next update when necessary to avoid unrelated vertices visibly sliding into one another.

The full final grid is also meshed separately for `Tree.usdc`. The top-down view is derived from occupied heights in the same grid. Consequently the displayed profile, removed volume and exported surface can be compared against one another.

## 6. What went wrong and what fixed it

### Missing passes and wrong depths

The first independent trial had 22 disconnected regions at an inspection slice. One was the tree wall. The other 21 were unwanted islands. A plausible camera view had hidden some of them.

We compared the occupied slice with the target polygon on the same grid, located the islands and added localized paths at the crown, branch recesses, outside edges and beside the trunk. The rerun left a single continuous wall surrounding one connected opening. The final depth histogram has only the intended levels.

| Depth below original top | XY cells | Interpretation |
|---|---:|---|
| 1 mm | 10,303 | Top of the raised wall |
| 19 mm | 55,697 | Pocket and surrounding floor |
| **Total** | **66,000** | **Entire 220 × 300 footprint** |

This gives an independent arithmetic check on the counter. Each XY cell covers 0.25 mm². The removed volume is `0.25 × (10,303 × 1 + 55,697 × 19) = 267,136.5 mm³`. The starting volume was 429,000 mm³. That leaves 161,863.5 mm³ by cell counting. The triangulated final solid measures about 161,869.77 mm³. The roughly 6.27 mm³ difference reflects how the surface interpolates between grid samples.

The final profile has **99.86% intersection over union** with the reconstructed target at the inspected slice. That statistic measures how closely the simulated cut followed our own design. It does not measure dimensional accuracy against the physical part in the video.

### The table passed through the housing

The user spotted this in the animation. The rear column occupied part of the table's swept space. The knee and slide were also parented to the moving table, causing both to follow X and Y.

We recessed the column, added ram guides, moved the front panels 35 mm forward, fixed the knee above the pan and assigned Y motion to the saddle. The casting stayed 900 × 500 mm. We checked both the actual program and a larger rectangular envelope covering the rated XY travel at the modeled height.

![Top-view diagram showing the former overlap, corrected column and two swept areas](Clearance.png)

*The rear gap is 183 mm on this program and 25 mm at full XY travel. At full travel the smallest side clearance is 3.5 mm. The panel and column positions are reconstruction choices.*

### The video looked right at frame boundaries but could be wrong between them

A program can retract, move across the stock and plunge between two consecutive video frames. If the scene stores only the two frame poses, the viewer interpolates a straight line between them. The animation can appear to cut through a wall even when the controller cleared it.

Comparing the original frame-only interpolation with the program vertices exposed deviations of up to about 30.36 mm in Y. We added 4,592 intermediate keys, producing 10,222 pose samples. The final audit checks all 4,628 move endpoints. The stock meshes still update on video frames. Use integer time codes when inspecting the recorded material state.

### The visible cutter and the simulated cutter disagreed

The helix geometry originally projected about 2% beyond the radius used by the milling model. The shaft extended 1 mm into the modeled holder. We adjusted the flutes and shaft to meet the 48 mm tool seat, corrected where the jaws sit on the vise and added a support for the lamp. The program and its resulting material removal stayed the same.

### The whole-machine check

The separate audit examined 16,641 pairs across six groups with different motion. They comprised 222 fixed components, 56 head parts, 12 table and fixture parts, the saddle, the rotating tool envelope and the stock. For the workpiece it checked that all 10,172 sampled tile bounds remained inside the original blank. That makes the intact blank a conservative obstacle for the holder even as metal is removed.

Most pairs could be separated using boxes covering their complete travel. Boxes around the oblique lamp arm and ram overlapped. A plane separating the arm vertices from the ram sweep established at least 72.6 mm of separation along its normal. Nine remaining contacts had specific functions. They were two ram guides, two sliding interfaces, the vise bed and two jaws, the tool seat and the intended cutting interface.

| Lowest point of component | Above original blank | Above jaw tops | Above vise body |
|---|---:|---:|---:|
| Quill | 146.5 mm | 168 mm | 172.5 mm |
| Upper spindle section | 122 mm | 143.5 mm | 148 mm |
| Holder nose | 29 mm | 50.5 mm | 55 mm |
| Cutter tip | 19 mm engagement | 2.5 mm | 7 mm |

These are vertical bounds. At the sampled frames the holder stayed at least 30 mm above the highest remaining stock surface. The 1 mm difference from the conservative 29 mm figure comes from the facing pass. All 261 rapid moves stayed above the initial stock or retracted vertically.

**No unresolved interference remained within this check.** It covered relative motion in this program. It excluded permanent joins inside rigid assemblies, actual tool exchange, deflection, runout, chips, cables, fixture variation and other unmodeled parts. The smallest modeled cutter-to-jaw margin of 2.5 mm cannot establish real-machine safety.

## 7. Synchronizing and rendering the comparison

The simulated program lasts 1,331.49 seconds, about 22 minutes 11 seconds. The source lasts 187.85 seconds. Applying a single speed multiplier would put several operations in the wrong shots. We used 36 program-to-frame anchors in `sync.json` and interpolated program time between them.

| End of operation | Frame | Video seconds | Program seconds |
|---|---:|---:|---:|
| Facing | 461 | 15.38 | 35.27 |
| Crown pocket | 1,403 | 46.81 | 167.88 |
| Perimeter | 2,510 | 83.75 | 649.88 |
| Removal of residual stock | 3,336 | 111.31 | 1,173.18 |
| Inner return | 3,940 | 131.46 | 1,220.40 |
| Outer return | 4,604 | 153.62 | 1,284.22 |
| Final retract | 5,430 | 181.18 | 1,331.49 |

The final pose remains on screen through the end of the source. These anchors synchronize recognizable events. Intermediate motion follows the generated NC program. An edited monocular video cannot uniquely determine the real axis trajectory.

NVIDIA Omniverse RTX rendered the close and wide cameras from the same time-sampled USD stage. Early previews left the pocket too dark, so we added work lights and adjusted the alloy material. Integration also exposed two concrete API issues. The render resolution needed an explicit integer vector, and the installed renderer returned an output object without context-manager support. The working version copies the mapped colour data while the render result is alive.

FFmpeg combined the original footage, both 960 × 540 renders, the stock view and telemetry into a silent 1920 × 1080 MP4. The inputs and final video each had 5,630 frames. Nine sampled frames, including the first and last, were compared with the four source streams. This checks assembly and timing of the encoded panels. It cannot verify the hidden movements of the original machine.

## 8. What an independent reviewer can reproduce

The project separates three questions.

| Question | Evidence | Conclusion |
|---|---|---|
| Did the simulation follow the generated program? | Controller endpoints, USD keys, checks on the two FMUs and the 5,630 frame poses | The programmed motion was reproduced to numerical precision. |
| Did the tool remove the intended material? | Height totals at every frame, final mesh, slice connectivity and target overlap | Volume counts agreed at every frame. The final mesh is watertight and the unwanted islands were removed. |
| Did the physical machine follow this exact program? | Camera fits, visible timing, the overlay and source video | The sequence is plausible. Exact equivalence remains unverified. |

A fresh extraction of the delivered ZIP was used to regenerate the program and run both FMUs. The motion arrays, stock-height data and machine audit matched the original run. During preparation of this account, all 44 entries in the package checksum manifest were verified again, along with the saved rerun's motion, stock and audit results. Those tests establish repeatability for this build.

### A practical inspection route

1. Watch `Comparison.mp4` around 46.8 seconds, 111.3 seconds and 151 seconds. Look at the pocket, finishing transition and front edge while comparing the two clocks.
2. Extract `ABENE_Fir.zip`. Open `ABENE_Fir.usdc` and inspect frame 0, a roughing frame such as 1,000, and frame 5,450. Select `/VHF680/Table/Stock/Close` or `/VHF680/Wide`. Open `Tree.usdc` separately to examine the remaining solid.
3. Read `Fir.H` alongside `sync.json`. Inspect `contour.py` for geometry assumptions, `simulate.py` for parsing, `drive.py` for scheduling and `model.cpp` for the numerical updates.
4. Read `report.json`, `verified.json`, `clearance.json`, `machine-check.json` and `moviecheck.json` for evidence at different stages. The small illustrated companion to this report includes copies of those records.
5. For a repeat run, use a separate working copy because the scripts regenerate outputs. On Windows x64, follow the Python environment instructions in the project README. The two compiled FMUs are included. Rebuilding their DLLs is optional.

```powershell
# Check the delivered scene before regenerating anything
python audit.py ABENE_Fir.usdc

# Regenerate the specific tree program, simulation and layered scene
python contour.py
python drive.py --bake
python lens.py
python audit.py Twin.usda
```

Rendering needs the separate RTX environment, and rebuilding the comparison needs the original silent source as `Source.webm`. The reference video and supplied PDFs are separate from the simulation ZIP. The generic example runs `simulate.py Test.H` followed by `export_run.py`. It supports a centred rectangular blank or an optional closed mesh within that blank. Generic intermediate stock snapshots have lower resolution than the final exported mesh.

### Where the result falls short of the original ambition

The original brief asked for any program and workpiece. The implemented parser covers a documented subset of linear Heidenhain-style commands, tool definitions, feed and spindle controls, incremental coordinates and simple repeats. Arbitrary cycles, controller-specific behaviour and arbitrary stock orientations remain outside it. The models are Windows x64 builds, and the field export uses a custom DLL function.

The most valuable next evidence would be the original NC and tool table, a measured fixture drawing, a timestamped axis trace and an inspection scan of the finished part. Those would let a reviewer replace assumptions, quantify timing error and compare the simulated surface with an independent physical measurement.

## Appendix A — The conversation that shaped the result

These are the user requests in order. The first twelve are preserved in the project log. The thirteenth commissioned this case study. File attachment wrappers are omitted, and the original local path is shortened for sharing. The text of the initial task file follows the requests.

**1. Starting the project**

> read the prompt and work in [project directory]\\gpt

**2. Providing the reference material**

> here are the documents

**3. Accessing the video**

> also access the video from youtube

**4. Requesting the 3D render and scene**

> render the actual 3d simulation in omniverse using the same camera angles as the youtube video and create a synchronized side by side mp4 . where is the simready file?

**5. Synchronizing motion and showing the complete machine**

> can you also synchronize the actual tool movements with the youtube video and add a view of the entire CNC machine in action below the side by side comparison?

**6. Connecting the program to both FMUs**

> can you generate a Heidenhain program from the tracked tool movements and run it through both FMUs so the actual material removal follows the tool, then rerender the synchronized comparison?

**7. Correcting passes and depths**

> can you correct the missing passes and cutting depths in the Heidenhain program so the final workpiece matches the christmas tree in the video, run it through both FMUs and rerender the synchronized comparison?

**8. Restricting artifacts**

> dont use any claude artifacts from other folders !

**9. Restricting information sources**

> do not use any knowledge found in the claude folder as well, you're naughty

**10. Reporting the table collision**

> the workpiece table is colliding with the housing

**11. Extending the collision check**

> can you check the entire CNC machine for collisions during the simulation, especially the spindle and tool holder against the workpiece and vise, fix any remaining issues and rerender the synchronized comparison?

**12. Requesting the activity record**

> when you're done give me a report on your activities from the first prompt and which prompts have been used until the final state

**13. Requesting this external case study**

> i'd like to get a detailed view on our process from the initial prompt to read the prompt file - what did you do, what where caveats you ran into, what did the user ask for, what did you check, what was your approach for creating the fmu and the simulation of the material removal, and everything you think is suited to give an external person gain more insight into us reaching the final state. give me an .md file

## Appendix B — Original task document

The following is the original brief, reproduced as source material. File references reflect the original project directory.

```markdown
here's a Video of a CNC milling machine creating a christmas tree from a metal block : https://www.youtube.com/watch?v=V4EFKOj-EkM 
Use the [image](abene_org.png) of a CNC milling machine, a [PDF](ABENE VHF-680 CNC.pdf) with the technical specs and also the [programming handbook](375_738-15.pdf) (see programming examples : 10.6 Programmier-Beispiele) to create a realistic [SimReady Overview — Omniverse SimReady](https://docs.omniverse.nvidia.com/simready/latest/index.html)  3d model of the CNC machine which also contains the FMU with the controller and also an FMU with a simulation of the CNC milling as continuous boolean substraction using distance fields. it should be possible to load and simulate any program and workpiece and output the cnc simulation and final workpiece result as a openusd file. 

create a program for the christmas tree seen in the video, execute it on the machine and create a side by side view of the video and the resulting simulation. 

use the omniverse libraries and any other skill from https://developer.nvidia.com/omniverse?size=n_12_n&sort-field=featured&sort-direction=desc you find appropriate.
```

