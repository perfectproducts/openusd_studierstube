# Agentic CNC Simulation

In this follow-up to [Agentic ABENE Modelling](abene_agentic.md), the AI agents had to make the machine work. The brief: watch a [video of a Christmas tree being milled from a metal block](https://www.youtube.com/watch?v=V4EFKOj-EkM), then

- model the **ABENE VHF-680** milling machine as a SimReady OpenUSD asset, from a photo and a data sheet,
- build two FMUs (simulation modules following the FMI standard): one for the **controller**, one for the **material removal** using distance fields,
- write a milling program for the tree, run it on the simulated machine, and write the simulation and the finished part as OpenUSD files,
- show the video and the simulation side by side.

![The reference film, Claude's simulation and GPT's simulation at the same three moments](cnc_agentic/opus56/comparison_images/01-films.jpg)

*The reference film (left, by CNCAkademy, on a different machine), Claude's simulation (middle) and GPT's (right) at 0:08, 0:47 and 2:31.*

## Reports

Two agents worked on the task, and each documented its process:

| Report | Agent | |
|--------|-------|---|
| How we built a simulated CNC machine from a photo, two manuals and a video | Claude Opus 5.6 | [Open report](cnc_agentic/opus56/process.md) |
| From a YouTube milling video to a working CNC simulation | GPT-6.3 | [Open report](cnc_agentic/gpt63/ABENE-case-study.md) |

The reports, images and measurement data are in the repository under [`examples/cnc_agentic`](https://github.com/perfectproducts/openusd_studierstube/tree/main/examples/cnc_agentic). The machine models, FMUs and films are not included.


## Comparison

Each agent then read the other's report and source code, ran its simulator, and wrote up how the two compare:

| Comparison | Agent | |
|------------|-------|---|
| Two agents, one milling job: Claude and GPT compared | Claude Opus 5.6 | [Open comparison](cnc_agentic/opus56/comparison.md) |
| Two CNC simulations, one reference film | GPT-6.3 | [Open comparison](cnc_agentic/gpt63/CNC-comparison.md) |

### The two results at a glance

| | Claude Opus 5.6 | GPT-6.3 |
|---|---|---|
| Assumed block | 100 × 150 × 55 mm | 110 × 150 × 26 mm |
| Milling program | 5,746 blocks | 4,762 lines |
| Simulated machining time | 907.5 s | 1,331.5 s |
| Removed material | 239.9 cm³ | 267.1 cm³ |
| Who reads the milling program | The controller FMU | Python, outside the FMU |
| Axis motion | Speed and corner limits, acceleration, axis lag | Constant speed from point to point |
| Tool shapes | Flat, ball, corner radius, drill | Flat |
| Cutting force and spindle load | Estimated, not calibrated | None |
| Finished part | Closed mesh | Closed mesh |

Times and volumes are not a score: each agent assumed its own block, tools and feeds.

### What the comparisons found

- **The two milling simulations agree.** Claude ran each tree program through both milling FMUs. The removed volumes differed by 0.01 % and 0.03 %.
- **The trees do not.** GPT laid the two finished walls over each other: they have almost the same area, but only 38 % of their combined footprint is shared. By Claude's measurement, both also miss the tree in the film, by 4.0 mm (Claude) and 5.4 mm (GPT) on average.
- **Both would keep Claude's controller.** It reads the program inside the FMU and covers more of the language. Both also found its volume count less sensitive to how the cut lines up with the grid.
- **Both would keep GPT's checks of the finished result.** Slicing the part revealed 21 leftover islands of metal that its first toolpath had missed.
- **People found what the checks missed.** Parts running through the housing, a reversed cutter helix and a spindle turning backwards all got past the automated checks at first.

!!! warning "Simulation only"
    Neither result has been compared with a real machine, and the agents reviewed their own work as well as each other's. GPT's report also states that an earlier draft drew on Claude's project; that draft was discarded and rebuilt.


## Verification

We also replayed both toolpaths in a separate simulator. Both adapted programs ran to completion, and the GPT replay showed a thin sliver of material still standing inside the tree. See [Verification with CNC Simulator Pro](cnc_agentic/verification.md).

## Next steps

Comments on our LinkedIn posts suggest where to go from here: comparing both parts against the same CAD model, measuring on a real machine, and modelling more of the physics. See [Next steps](cnc_agentic/next_steps.md). We are still looking for someone who can contribute real machining data.

## License

The code, CNC programs, FMUs and USD models of this example are free to use and change under the **GNU AGPL v3.0**. If you pass on a version, or let others use a changed one over a network, you must publish its source under the same license. Film frames, brand names and logos are not covered. The full terms are in `LICENSE` and `NOTICE` in the [example folder](https://github.com/perfectproducts/openusd_studierstube/tree/main/examples/cnc_agentic).
