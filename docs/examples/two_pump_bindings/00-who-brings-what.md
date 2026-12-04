---
hide:
  - toc
---

# 00 · Who brings what, when and why

A digital twin of a plant is not written by one team in one go. Each piece arrives from a different party, in a different phase of the project, for a reason of its own, and it changes later on its owner's schedule, not on ours. Before we build anything, let's meet the people behind each layer and file of this tutorial, and the order in which they show up.

![Swimlanes: eight roles across six project phases, each deliverable tagged with its chapter](img/workflow.svg)

The roles and phases are this scenario's; a real project may split them differently (an EPC contractor may plan *and* commission, for example). What carries over is the principle: **whoever knows a fact first, and is accountable for it, authors it, in a layer or file of their own.**

## The six phases

| Phase | What happens | What exists afterwards |
|---|---|---|
| 1 · Product | The manufacturer develops the pump model, long before this plant | a product type, its data and a simulation model |
| 2 · Design | Hall 1 is planned: positions, slots, piping diagram; the standby concept is simulated | planned slots with location IDs, a P&ID, design results |
| 3 · Build & commission | Pumps and CDU are installed, the BMS is engineered and tested | which unit sits in which slot (serials), which BMS device monitors it |
| 4 · Integrate | Live data is connected to the twin, and its meaning is agreed | a contract, an adapter, alarm owners, fault codes, a live view |
| 5 · Operate | The plant runs; P-101 trips under full load | live values, alarms, an incident timeline |
| 6 · Service | P-101 is replaced by a new unit | an updated record of what is installed, and a passport question |

## The roles

| Role | Brings, in this tutorial | Phase | Why them | Chapters |
|---|---|---|---|---|
| **Pump manufacturer** | the pump type (`pump_type.usda`), the type passport and template layers, a passport per delivered serial | 1, 3, 6 | knows the product; as the economic operator placing it on the market, it is responsible for the passport under the ESPR | [01](01-pump-type.md), [13](13-passport.md) |
| **Plant planner** | the hall layout (`as_planned.usda`): placement, slot names, `aif_location`, `role` | 2 (5) | decides where things go before any unit exists | [02](02-planned-hall.md), [12](12-survives.md) |
| **P&ID drafter** | the piping diagram (`schematics.usda`): the P-101 symbol | 2 | process engineering's view, which operators read | [03](03-pid-symbol.md) |
| **Simulation engineer** | the co-simulation that verifies the standby concept (`results.csv`) | 2 | answers "is a 15 s standby delay enough?" before the plant runs | [14](14-outlook.md) |
| **Commissioning + BMS integrator** | what was built (`as_built.usda`: serials, BMS device IDs), the BMS point list, the trip and standby logic | 3 | only now are units installed and BMS devices engineered | [04](04-as-built.md), [07](07-bms-adapter.md), [08](08-alarm-owners.md) |
| **Twin integrator** (us) | the CDU's missing BMS ID (`bms_overlay.usda`), the contract, the adapter, values and colours on the prims | 4 | connects live data, and owns nothing of the plant model | [05](05-cdu-overlay.md), [06](06-contract.md), [07](07-bms-adapter.md), [10](10-values-and-colors.md) |
| **Facility operations** | the 45 °C limit (`rules.json`), the fault-code catalogue, and the run itself | 4, 5 | accountable for the racks' cooling, and the ones reading every alarm | [08](08-alarm-owners.md), [09](09-fault-codes.md), [11](11-pump-trip.md) |
| **Service** | the replacement record (`as_serviced.usda`) | 6 | did the work on site, so knows which unit is in the slot now | [12](12-survives.md) |

## Why the tutorial's order differs from the project's

We meet the parties in the order their work *depends* on each other, which is almost the project's order. Two exceptions: the co-simulation (phase 2) appears in chapter 14, because Part 2 only needs its output; and the passport (phases 1, 3 and 6) gets chapter 13, after the binding, because it builds on the identities set up earlier.

## The hand-offs to watch

Most trouble in a multi-owner twin happens at a hand-off, where one party's change silently affects another's layer. This tutorial meets each of these:

* **Planner → commissioning.** `as_built.usda` addresses prims by path, so commissioning depends on the planner's slot names. A later rename in `as_planned.usda` alone orphans the BMS IDs. *Chapter 12.*
* **Commissioning → integrator.** The CDU arrives without a BMS ID. The integrator fills the gap in an overlay and must hand it back. *Chapter 05.*
* **BMS integrator → operations.** Each alarm needs exactly one decider: the BMS for a pump trip, operations' rule for the supply limit. *Chapter 08.*
* **Operations → everyone who reads alarms.** One fault-code catalogue, so console, dashboard and twin say the same thing. *Chapter 09.*
* **Service → manufacturer.** A replaced unit needs a passport, and the twin's record of the unit changes. Neither happens by itself. *Chapters 12 and 13.*

Each chapter starts with a short **In the project** box: who contributes that chapter's piece, in which phase, and why it's them.

!!! question "Discussion"
    Pick one row of the roles table. In your organization, which team would that be, which tool would they author it in, and would they accept owning an OpenUSD layer?
