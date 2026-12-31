# Next steps

This example started as a benchmark for one-shot 3D model reconstruction with generative AI. It is turning into a benchmark for reconstructing digital twins. The ideas below come from comments on our LinkedIn posts about [Claude’s simulation](https://www.linkedin.com/posts/michael-wagner-64873328_openusd-genai-santafacturing-activity-7541166505242025984-LNfp), [GPT’s simulation](https://www.linkedin.com/posts/michael-wagner-64873328_genai-openusd-digitaltwin-activity-7543698350584307713-yKjp), the [mutual reviews](https://www.linkedin.com/posts/michael-wagner-64873328_openusdstudierstube-genai-digitaltwin-activity-7544026760632279040-NP9B) and the [CNC Simulator Pro replay](https://lnkd.in/p/dqfafYiF). They are suggestions, not a schedule.

!!! tip "Can you contribute machining data?"
    We are looking for someone who can run the programs on a real CNC machine or share measured machining data.

## Compare the parts before the times

- **Check both parts against the same CAD model and tolerance.** A 12-minute and a 20-minute program can only be compared once both deliver the same part. The leftover material in the GPT replay suggests they do not yet. *([Björn Groenewold](https://lnkd.in/p/dM8jifVQ))*
- **Compare more than machining time.** Surface finish and other relevant parameters belong in the comparison too. *([Mukul Bhardwaj](https://www.linkedin.com/posts/michael-wagner-64873328_genai-openusd-digitaltwin-activity-7543698350584307713-yKjp))*

So far, each agent designed its own tree and chose its own block, so this needs a shared CAD model first.

## Test on a real machine

- **Cut both trees on a real CNC machine.** *([Robert Smak](https://www.linkedin.com/posts/michael-wagner-64873328_openusdstudierstube-genai-digitaltwin-activity-7544026760632279040-NP9B))*
- **Compare the simulated spindle load with the real cut.** A program without collisions can still be too aggressive for the machine’s rigidity. That only shows in the load trace or the surface finish. *([Mózes Nader](https://www.linkedin.com/posts/michael-wagner-64873328_openusd-genai-santafacturing-activity-7541166505242025984-LNfp))*
- **Log actual against programmed feed.** If the control cannot process the many moves under 1 mm fast enough, the feed drops and the shorter program may lose its lead. *([Thạch Đinh Văn](https://lnkd.in/p/dqfafYiF))*
- **Validate against real machining data.** A visual match, or two language models reviewing each other, does not prove technical performance. *([Tom Bengsch](https://lnkd.in/p/dUTbphPm))*

## Model more of the physics

- **Cover what decides whether a part can be machined:** cutting forces, heat, cooling, tool wear, machine dynamics and material properties. *([Tom Bengsch](https://lnkd.in/p/dUTbphPm))*
- **Look at cutter load and wall deflection.** With walls this thin, geometric material removal alone will not show either. *([Mike Ponomarenko](https://www.linkedin.com/posts/michael-wagner-64873328_openusdstudierstube-genai-digitaltwin-activity-7544026760632279040-NP9B))*
- **Account for tool wear and setup variation.** Bad parameters should fail in the digital twin, not on the machine. *([Mohammad Rouful Azim](https://www.linkedin.com/posts/michael-wagner-64873328_genai-openusd-digitaltwin-activity-7543698350584307713-yKjp))*

Today, only Claude’s simulation estimates cutting force and models axis acceleration, and its force estimate is not calibrated. Neither simulation covers heat, tool wear or wall deflection.

## Measure the effort

- **Count the extra prompting.** How much help each model needs to reach a usable result matters as much as the result, because that is the real cost in production. *([Vasanth Azmira](https://www.linkedin.com/posts/michael-wagner-64873328_genai-openusd-digitaltwin-activity-7543698350584307713-yKjp))*
- **Try the models as a team.** One could build the model, the other could add textures and light, and then each could check the other’s work. *(Inspired by how [Christian Wauben](https://www.linkedin.com/posts/michael-wagner-64873328_genai-openusd-digitaltwin-activity-7543698350584307713-yKjp) uses them)*

## Already done

- **Let the models review each other**, which [Itamar Iliuk](https://www.linkedin.com/posts/michael-wagner-64873328_genai-openusd-digitaltwin-activity-7543698350584307713-yKjp) wanted to see: [Opus-vs-GPT](opus56/comparison.md) and [GPT-vs-Opus](gpt63/CNC-comparison.md).
- **Replay the programs in an independent CNC simulator**, suggested by [Mike Ponomarenko](https://www.linkedin.com/posts/michael-wagner-64873328_openusdstudierstube-genai-digitaltwin-activity-7544026760632279040-NP9B): [Verification](verification.md).
- **Measure how close the shape came to the real tree**, asked by [Yongseok Cho](https://www.linkedin.com/posts/michael-wagner-64873328_openusd-genai-santafacturing-activity-7541166505242025984-LNfp): by Claude’s measurement, the trees miss the one in the film by 4.0 mm (Claude) and 5.4 mm (GPT) on average. See the [overview](../cnc_agentic.md).
