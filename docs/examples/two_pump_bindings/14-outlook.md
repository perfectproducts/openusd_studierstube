---
hide:
  - toc
---

# 14 · Outlook: co-simulation and passport sources

![Chapter 14 illustration](img/14.svg)

!!! abstract "In the project: Simulation engineer and pump manufacturer · phases 1 and 2"
    The co-simulation was the design team's answer to "is the standby concept fast enough?", built from the manufacturer's model and per-unit parameters. The passport services are where the manufacturer publishes what the passport chapter read locally. See [who brings what](00-who-brings-what.md).

We've followed one reading from a BMS point to a prim, and in chapter 13 one pump from its prim to its passport. Two questions are still open: where does `results.csv` come from, and where would a real passport be served from? The repository answers both, each in a branch of its own. Here is a short tour, so you know where to look.

**You start with:** `checkpoints/14/` (the layers of chapter 13). **New:** nothing in this tutorial; pointers into the repository.

## Where the data comes from: `fmu-cosim` (merged into main)

`sim/` holds the co-simulation that produced the replayed data:

* `sim/modelica/FWS.mo`: the loop as Modelica models (pump with its curve, pipes, loop hydraulics, CDU heat exchanger, TCS loop, chiller, BMS duty/standby controller, GB300 load). All plant data is illustrative;
* `sim/fmus/*.fmu`: those models compiled as FMUs;
* `sim/FWS_Loop1.ssd`: an SSP system description that wires the FMUs together;
* `sim/params/SN-A1001.ssv`, `SN-A1002.ssv`: a **parameter set per physical unit**, named by serial number. These are exactly the files that chapter 13's passports point to in their Simulation Models submodel;
* `sim/run_cosim.py`: runs the system and writes `sim/out/results.csv`.

The co-simulation is the field bus's stand-in. The BMS replay adapter is still the only reader of its output, so nothing in Part 2 depends on how the CSV was made. It runs with FMPy (`requirements-sim.txt`); see the repository README.

## Where passports are served from: `dpp-metadata` (branch)

Chapter 13 read passports from local OpenUSD layers. The branch `dpp-metadata` extends the HTML dashboard with a passport panel that reads the same kind of record from one of three sources:

* an **AAS server** (Eclipse BaSyx: discovery, registry, repository), where the client follows `derivedFrom` and merges type and instance itself;
* **OpenUSD passport layers pulled from SyncTwin**, where composition does the merge, as in chapter 13;
* **OpenUSD passport layers read on demand from Omniverse Storage**.

The join is the one from chapter 13: `sourceIds.bms` says *which live data*, `sourceIds.wilo_asset` says *which physical unit*. After the replacement in chapter 12, SN-A1003 has no passport record, and the dashboard reports it as *unresolved*. Those sources need running servers, so they're outside this tutorial.

## Where it fits

```mermaid
flowchart LR
  SIM["sim/ · FMUs + SSP<br/>params per serial"] --> CSV["results.csv"]
  CSV --> R["BMS replay"] --> S["service"] --> U["clients"]
  P["prim P_101"] -- "sourceIds.bms" --> S
  P -- "sourceIds.wilo_asset" --> D["passport<br/>AAS · SyncTwin · Omniverse Storage"]:::new
  D -. "ParamFile = SN-A1001.ssv" .-> SIM
  classDef new stroke:#2563eb,stroke-width:3px
```

The pattern is the same as in the rest of the tutorial: an ID on the prim, owned by the system that issued it, resolved by whoever needs it.

## Where we are

That closes the loop: a scene from five owners, live BMS data with clear alarm ownership, a binding that survives renames done properly and replacements, and a passport for every unit that has one. In [Architecture](architecture.md) we put it all on one page, and in the [hands-on recap](exercises.md) you can try it yourself.

!!! question "Discussion"
    The co-simulation's parameter sets are named by serial number, and the passport points to them. After the replacement in chapter 12, which parameter set should the simulation use for slot P-101, and who should provide it?
