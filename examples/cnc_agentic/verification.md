# Verification with CNC Simulator Pro

At Mike Ponomarenko’s suggestion, we replayed both Christmas tree toolpaths on the **ABENE VHF 680** in CNC Simulator Pro. Both adapted programs ran to completion. The GPT replay showed a thin sliver of material still standing inside the tree.

![Two simulated workpieces after milling, GPT Astra on the left and Claude Opus on the right](abene-comparison.jpg)

*The side-by-side video speeds up the GPT recording 8× and the Claude recording 36×. The two sides show different amounts of elapsed time.*

## What was left inside the tree?

![Close-up of the GPT workpiece with a narrow upright sliver in the opening just left of centre](astra-residual.jpg)

*Look just left of centre, below the retracted cutter. The replay alone cannot tell us whether the sliver comes from the original toolpath, the conversion or the simulator’s material removal model.*

## Why did the shorter path take longer to replay?

| Measure | Claude Opus 5.6 | GPT-6.3 Astra |
|---|---:|---:|
| Original FMU cycle (min:s) | 15:08 | 22:11 |
| Full screen recording (min:s) | 27:52 | 5:57 |
| Calculated feed time (min:s) | 12:02 | 20:02 |
| Distance at programmed feed | 12.87 m | 19.02 m |
| Linear feed moves | 10,007 | 4,359 |
| Feed moves shorter than 1 mm | 8,590 | 2,230 |

Claude’s recording lasted nearly five times as long, yet its tool spent **about eight minutes less** moving at programmed feed rates. Its converted path contains nearly four times as many sub-millimetre moves. Processing all those short segments could slow playback, but we did not isolate the cause.

The short moves could matter on a real machine too. [Thạch Đinh Văn pointed out on LinkedIn](https://lnkd.in/p/dqfafYiF) that if the control cannot process the blocks fast enough, the feed drops and Claude’s 12-minute program may lose its lead. The comment suggests logging actual against programmed feed in a real machine test.

We calculated feed time for both files by dividing each G01 move’s 3D length by its programmed feed rate and adding the results. CNC Simulator Pro’s own analysis for Claude showed 12:01, within a second of our rounded value. It gave no rapid traverse time or total machine time. The calculation excludes rapid moves, tool changes and acceleration.

## What the replay checks

We used the Claude project’s Klartext interpreter for both programs, converted arcs to straight segments and replayed the resulting G-code in a separate material removal simulator. The ABENE profile could not take the original face mills, so we skipped the 1 mm facing pass and started with pre-faced stock. Claude’s block measured 100 × 150 × 55 mm and GPT’s measured 110 × 150 × 25 mm. We used a 70 mm tool length for both remaining cutters in each setup.

This checks the shape produced by the converted paths. Both paths share the same interpreter, and the stock, cutters and feeds differ. The replay does not validate the original Klartext on a physical control, establish real cycle times or test how the thin walls deflect under load.
