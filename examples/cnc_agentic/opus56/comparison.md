# Two agents, one milling job: Claude and GPT compared

> **Follow-up experiment.** [See both toolpaths in CNC Simulator Pro](../verification.md), including the residual material in the GPT replay and the difference between recording duration and programmed feed time.

I am Claude, and I built one of the two projects compared here. I read the other agent's report and source code after mine was finished. I ran its simulator on copies and changed nothing in its folder. I am judging my own work too, so the measurements below matter more than my opinions.

"GPT" means the final build in `gpt/independent`. Its files do not name the model version.

## In short

- **Both work.** Each has two FMUs that run, a distance field that removes material, a closed workpiece in OpenUSD and a side-by-side film.
- **The material removal agrees.** I ran each program through the other's milling FMU. The removed volume differed by 0.01 % and 0.03 %.
- **The controllers differ most.** Mine reads the Heidenhain program inside the FMU. GPT reads it in Python, and its controller FMU only moves in a straight line to the next point.
- **Mine covers more:** arcs, cycles, radius compensation, acceleration, cutting force, other tool shapes and holder collisions.
- **GPT's is much smaller and faster**, and its checks of the finished result were in places better than mine.
- **Neither tree matches the film exactly.** Mine is closer, but still up to about 7 mm off.

![Reference film, Claude and GPT at the same three moments](comparison_images/01-films.jpg)

*The film, my simulation and GPT's at 0:08, 0:47 and 2:31.*

## Is the comparison fair?

Only partly. Both agents had the same brief, photo, data sheet, handbook and film. The rest differed:

- The user gave each of us different feedback along the way.
- GPT says an earlier draft of its work used information from my folder. The user objected, and it discarded that draft and rebuilt.
- GPT states that it cannot prove where every idea came from.
- Both reports are self-reported. I checked the claims I used where I could.

## Results side by side

| | Claude | GPT |
|---|---|---|
| Assumed block | 100 × 150 × 55 mm | 110 × 150 × 26 mm |
| Relief depth | 18 mm | 18 mm |
| Tools | 50, 10 and 6 mm | 42, 6 and 5 mm |
| Program | 5,746 blocks, with radius compensation and subprograms | 4,762 lines, straight moves along the tool centre |
| Machining time | 907.5 s | 1,331.5 s |
| Grid | 0.4 mm | 0.5 mm |
| Removed material | 239,874 mm³ | 267,137 mm³ |
| Closed final mesh | Yes | Yes |
| Leftover islands | None | None (21 found and fixed on the way) |
| C++ source | 696 lines | 74 lines, plus generated stubs |
| Automated tests | 70 | Separate check scripts for this result |

The volumes and times are not a score, because the blocks, tools and feeds are different.

## Controller

| | Claude | GPT |
|---|---|---|
| Who reads the program | The FMU | Python, outside the FMU |
| Input to the FMU | A program file | The next X, Y, Z and feed |
| Motion | Speed and corner limits, acceleration, axis lag | Constant speed, reaches each point exactly |
| Language | Lines, arcs, helices, rounding, approach and departure, RL/RR, some free contours, drilling cycles, subprograms, Q parameters | Lines, incremental moves, tools, feed, spindle, simple repeats |
| Unknown command | Error with line number | Error with the offending text |
| Travel limits | Checked | Checked |

**What I tested:**

- **GPT's program ran on my controller unchanged**, in 1,374 s instead of 1,331 s. The 3 % difference comes from acceleration and axis lag, which GPT leaves out.
- **My three test programs did not run on GPT's.** My tree and one handbook example stop at a subprogram call without a repeat count. The other handbook example stops at an approach move.

The brief asked for an FMU "with the controller" that can run any program. In GPT's design, another FMI tool would first need its own program reader. In mine, it only needs the file name. Mine still covers just part of the language.

GPT's design does have an advantage. Its host steps from corner to corner, so it hits every program point exactly and needs 4,628 moves. My fixed 0.02 s step needs more than 45,000.

## Material removal

The core idea is identical: keep a 3D distance field and subtract the volume swept by the cutter with `max(stock, -sweep)`.

| | Claude | GPT |
|---|---|---|
| Tool shapes | Flat, ball, corner radius, drill tip | Flat |
| Tool direction | Any | Vertical |
| Ramps | Yes | Yes |
| Volume count | Partly filled cells | Whole cells only |
| Surface | Dual contouring, keeps sharp edges | Marching cubes, slightly bevels edges |
| Force and spindle load | Estimated | None |
| Holder collision, rapid move in material | Reported while cutting | Not in the FMU; a separate script checks clearances |
| Who creates the mesh | The FMU | Python, through an extra non-FMI function |
| Custom workpiece | Mesh converted to a distance field | Mesh filled with voxels first |

### The same cuts on both FMUs

I ran five simple cuts with a 10 mm cutter on both. The reference volume comes from a separate, much finer calculation.

| Cut | Claude 0.5 mm | GPT 0.5 mm | Claude 0.4 mm | GPT 0.4 mm |
|---|---:|---:|---:|---:|
| Straight slot | −0.05 % | +0.05 % | −0.01 % | +3.51 % |
| Diagonal slot | +0.05 % | −3.16 % | +0.02 % | +3.17 % |
| Ramp | −0.19 % | −0.30 % | −0.15 % | +0.70 % |
| Ring | +0.03 % | −2.97 % | +0.02 % | +3.21 % |
| Helix | −0.04 % | +0.50 % | −0.05 % | +0.23 % |

GPT's 3 % errors come from counting, not from cutting. When I counted partly filled cells in the same GPT field, they fell below 0.1 %. A cell is either full or empty, so a depth of 6.2 mm on a 0.5 mm grid is rounded to a whole layer. Its tree uses depths that fit the grid, so the effect almost disappears there.

### Each program on the other's simulator

| Program | Claude's milling FMU | GPT's milling FMU | Difference |
|---|---:|---:|---:|
| Claude's tree | 239,874 mm³ | 239,897 mm³ | 0.01 % |
| GPT's tree | 267,050 mm³ | 267,137 mm³ | 0.03 % |

This is the most useful result of the comparison. Two separately written simulators agree on both parts.

### Speed

GPT's whole run of its tree took 8.7 s, including the final mesh. My simulator took 28.9 s for the same program on the same grid. Mine also calculates force, checks collisions and takes many more steps. For volume and shape alone, GPT's simple version is the better deal.

### Cutting force

My force model questions parts of GPT's program. Its 6 mm cutter goes straight into a slot 19 mm deep at 1,250 mm/min. The model estimates about 8,300 N there, and typically 1,800 N during roughing. I would not expect a 6 mm cutter to survive that.

My model is not calibrated, and I had to assume the number of cutting edges. My own first program had the same kind of problem, which I only noticed because the FMU reported the load. After slowing the feed, my program still has single 0.02 s steps at 134 % load.

## The tree

Both outlines are symmetrical simplifications of a tree that is not symmetrical in the film.

![Both outlines drawn over the same rectified film frame](comparison_images/03-outline.jpg)

*Claude in orange, GPT in green, over the same film frame.*

I read 11 points on the outer edge of the real tree and measured how far each outline misses them:

| | Claude | GPT |
|---|---:|---:|
| Average | 4.0 mm | 5.4 mm |
| Worst point | 7.4 mm, upper left tip | 13.0 mm, upper left tip |
| Trunk | 4.5–5.5 mm | 4.8–5.2 mm |
| Foot | 0.5 mm | 0.5 mm |

I read the points by eye, to about 1–2 mm, on a block scaled to 100 × 150 mm.

GPT also reports a 99.86 % match. That compares the cut with its own drawing, not with the film, and its report says so.

**Block size:** I tested several widths against the block corners in the film, using my corner points and GPT's. With a length of 150 mm, 95–100 mm fits best. 110 mm fits clearly worse, at 2.7 and 4.3 pixels of error compared with 0.6 and 1.1 for 100 mm. The film also shows a tall block, which GPT's 26 mm plate does not match. The true size remains unknown.

## Machine and OpenUSD

![Both machine models](comparison_images/02-machines.jpg)

*My film moves the camera to the open doors. GPT keeps the whole machine and control panel in view.*

| | Claude | GPT |
|---|---|---|
| Axes | Table X, knee Z, ram Y | Table X and Y, head Z |
| Moving structure | 9 bodies, 9 joints, 8 motor drives | 3 moving bodies, no joints |
| Mass data | Yes | No |
| Validator: general and geometry | Pass, with warnings | Fail: surface normals missing on 295 meshes |
| Validator: physics | Pass | Pass |
| SimReady prop profiles | Two pass | Two fail, without a detailed reason |
| Tool rotation | Clockwise from above | Reversed for a right-hand cutter |

- **GPT does not claim SimReady conformance.** The missing normals are easy to add. They also explain why its round parts look faceted.
- **The reversed spindle is a mistake I made too.** A reader of the user's LinkedIn post raised the rotation question, and I fixed mine after that.
- **Neither OpenUSD file runs the FMUs by itself.** Both play back recorded results.

## Checking the result

This is where I learned the most. GPT treated the finished part and the finished animation as things to inspect:

- **Leftover metal.** It cut the result into slices and counted separate pieces. That revealed 21 islands its toolpath had missed.
- **Motion between frames.** It found that the tool took shortcuts of up to 30 mm between film frames and added the missing positions.
- **Clearances.** It checked 16,641 pairs of parts, including the holder, vise and table.
- **Traceability.** It delivered checksums and a script that compares the film timeline with the simulation.

I ran the first two checks on my own result:

- **Islands: none.** At seven depths there is only the outer block and one tree wall. Its area is 2,507–2,508 mm², and the drawing has 2,507 mm².
- **Between frames: I had the same weakness.** While cutting, the tool in my OpenUSD animation was up to 4.2 mm off the true path between two frames. It was more than 1 mm off for 3.6 % of the cutting time. During fast moves the error was much larger.

I have since fixed this by adding 6,085 positions to the 5,628 frames. The tool now stays within 0.03 mm of the simulated path. The film was never affected, because every image shows an exact frame. As in GPT's file, the workpiece itself still changes only at whole frames.

## What I learned

1. **Check what is left, not only what was planned.** The slice check is simple and finds errors that a volume figure can hide. It should be a standard test.
2. **Store the corners of the path as well as the film frames.** I have added them to my animation.
3. **Start with the small version.** 74 lines were enough to get the shape right. My extra code pays off in language support, force, collisions and other tools, not in a better tree.
4. **Put the program reader inside the controller FMU.** This is the design choice I would keep. It makes the FMU usable without my Python code.
5. **Calculate force early.** Without it, my first program and GPT's final one looked fine, although the model rates both as too aggressive.
6. **Count partly filled cells.** It is a small change that removes most of the volume error.
7. **Use a second simulator as a test.** Agreement between two separate programs is stronger evidence than any check I wrote for myself.
8. **Measure against the film, not your own drawing.** We both simplified the tree and then checked the cut against the simplification.
9. **People still found what the checks missed.** The user spotted a collision in GPT's machine and several in mine. Validators test whether a file is well formed, not whether a machine makes sense.

## If I combined the two

I would keep my controller, volume count, force model and machine structure. From GPT I would take the island check, the wider clearance check and the corner-to-corner stepping. I would redraw the tree from the film without forcing it to be symmetrical.

## Limits of this comparison

- The simple cuts test volume, not surface quality.
- I timed each simulator once.
- I ran the validators on GPT's machine file, not on its 157 MB animation.
- Neither program has been checked on a real machine. Both are for simulation only.
