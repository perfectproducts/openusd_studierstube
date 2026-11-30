# 13 · Outlook: co-simulation and passports

![Chapter 13 illustration](img/13.svg)

We've followed one reading from a BMS point to a prim. Two questions were left open on purpose: where does `results.csv` come from, and what do the *other* IDs on the pump (`wilo_asset`, `wilo_product`) lead to? The repository answers both, each in a branch of its own. Here is a short tour, so you know where to look.

**You start with:** `checkpoints/13/`. **New:** nothing in this tutorial; pointers into the repository.

## Where the data comes from: `fmu-cosim` (merged into main)

`sim/` holds the co-simulation that produced the replayed data:

* `sim/modelica/FWS.mo`: the loop as Modelica models (pump with its curve, pipes, loop hydraulics, CDU heat exchanger, TCS loop, chiller, BMS duty/standby controller, GB300 load). All plant data is illustrative;
* `sim/fmus/*.fmu`: those models compiled as FMUs;
* `sim/FWS_Loop1.ssd`: an SSP system description that wires the FMUs together;
* `sim/params/SN-A1001.ssv`, `SN-A1002.ssv`: a **parameter set per physical unit**, named by serial number, which is the same serial as in `wilo_asset`;
* `sim/run_cosim.py`: runs the system and writes `sim/out/results.csv`.

The co-simulation is the field bus's stand-in. The BMS replay adapter is still the only reader of its output, so nothing in Part 2 depends on how the CSV was made. It runs with FMPy (`requirements-sim.txt`); see the repository README.

## What the other IDs lead to: `dpp-metadata` (branch)

The branch `dpp-metadata` extends the HTML dashboard with **Digital Product Passports**. On the same prim, it joins two IDs:

* `sourceIds.bms`: *which live data*, the binding we used throughout;
* `sourceIds.wilo_asset`: *which physical unit*, and from there the unit's passport.

The passport record can come from an AAS server, from OpenUSD passport layers pulled from SyncTwin, or from Omniverse Storage. Values are tagged `instance` or `type`, following the `kind` field we met in chapter 01. After the replacement in chapter 12, SN-A1003 has no passport record yet, and the dashboard reports it as *unresolved*, which is not the same as a missing value. Those sources need running servers, so they're outside this tutorial.

## Where it fits

```mermaid
flowchart LR
  SIM["sim/ · FMUs + SSP<br/>params per serial"] --> CSV["results.csv"]
  CSV --> R["BMS replay"] --> S["service"] --> U["clients"]
  P["prim P_101"] -- "sourceIds.bms" --> S
  P -- "sourceIds.wilo_asset" --> D["passport (dpp-metadata)"]:::new
  SIM -. "same serial" .- P
  classDef new stroke:#2563eb,stroke-width:3px
```

The pattern is the same as in the rest of the tutorial: an ID on the prim, owned by the system that issued it, resolved by whoever needs it.

## Where we are

That closes the loop: the scene from five owners, live BMS data with clear alarm ownership, and a binding that survives renames done properly and replacements. In [Architecture](architecture.md) we put it all on one page, and in the [hands-on recap](exercises.md) you can try it yourself.

!!! question "Discussion"
    The co-simulation's parameter sets are named by serial number. After the replacement in chapter 12, which parameter set should the simulation use for slot P-101, and how would it find out?
