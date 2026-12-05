---
hide:
  - toc
---

# 00 · Who brings what, when and why

A digital twin is not written by one team in one go, not even for a single 3D printer. The product description, the serial number, the place on the floor, the IDs in three information systems, the alarm threshold and the colour scale each come from a different party, in a different phase, for a reason of their own. Before we build anything, let's meet the people behind each layer and file of this tutorial, and the order in which they show up.

Remember the [scenario](index.md#the-scenario-our-print-shop): we run the print shop. So apart from the printer manufacturer, every role below is a team or a tool **inside our own organization**. The hand-offs between them are hand-offs between our own departments, which doesn't make them any easier.

![Swimlanes: nine roles across five phases, each deliverable tagged with its chapter](img/workflow.svg)

The roles and phases are this scenario's; a real organization may split them differently (in a small print shop, one person may be asset owner, layout planner *and* twin integrator). What carries over is the principle: **whoever knows a fact first, and is accountable for it, authors it, in a layer or file of their own.**

## The five phases

| Phase | What happens | What exists afterwards |
|---|---|---|
| 1 · Product | The manufacturer describes the printer model once, for every customer | a product type that any number of printers can reference |
| 2 · Purchase & install | We buy one printer and set it up on our shop floor | a physical asset with its serial number, and its place on the floor |
| 3 · Integrate | The fleet manager, the ERP system and maintenance learn about the printer, and its live data is connected | one binding layer per system, a contract, an adapter, a client that writes to the session layer |
| 4 · Operate | The printer runs; operations decides what its readings mean | an alarm rule and a colour scale, decided once for every client |
| 5 · Extend | A new sensor, a second system's data, a second printer and a new application arrive | fragments and files added next to the existing ones, without rebuilding them |

## The roles

| Role | Brings, in this tutorial | Phase | Why them | Chapters |
|---|---|---|---|---|
| **Printer manufacturer** | the product type (`printer_type.usda`) and its representations (detailed, simplified, simulation) | 1, 5 | knows what every printer of the model looks like; publishes it once for all customers | [01](01-product-asset.md), [18](18-variants.md) |
| **Asset owner** | the physical assets (`printer_01.usda`, `printer_02.usda`) with their serial numbers | 2, 5 | bought the printer, so knows which unit it is. (In practice the serial comes from the manufacturer's digital product passport; we author it ourselves to keep things simple, see [chapter 02](02-physical-identity.md).) | [02](02-physical-identity.md), [17](17-second-printer.md) |
| **Layout planner** | the shop-floor layout (`shopfloor.usda`): where each printer stands, the prim name it gets, and the room as a payload | 2, 5 | decides the floor plan, for every printer it adds | [03](03-spatial-context.md), [17](17-second-printer.md) |
| **Fleet team** | the fleet binding (`fleet_binding.usda`, `PRN-01`), the adapter for the print-farm records, the nozzle-sensor fragment | 3, 5 | runs the print-farm fleet manager, the system that sends the readings | [04](04-fleet-identity.md), [10](10-fleet-adapter.md), [15](15-additional-measurement.md) |
| **ERP team** | the ERP binding (`erp_binding.usda`, `EQ-4711`) and, later, the ERP fragment that lets its data flow | 3, 5 | owns the equipment record in the ERP system | [05](05-erp-identity.md), [16](16-second-system.md) |
| **Maintenance team** | the maintenance binding (`maintenance_binding.usda`, `M-0815`) | 3 | knows the printer under its maintenance ID | [06](06-maintenance-identity.md) |
| **Twin integrator** (you, in this tutorial) | the root layer `twin.usda`, the identity index, the session-layer client, the base contract | 3 | connects the systems to the stage, and owns no fact about the printer | [04](04-fleet-identity.md), [07](07-inspect-and-mute.md), [08](08-resolve-identities.md), [09](09-session-state.md), [11](11-measurement-contract.md), [12](12-event-to-stage.md) |
| **Operations** | the alarm rule (`rules.json`, above 60 °C) and the colour scale (`view.json`, 40 °C blue to 60 °C red) | 4 | accountable for the printers in production, and the ones reading every alarm | [13](13-alarm-rule.md), [14](14-presentation.md) |
| **Planning application** | its own view (`planning_view.usda`): a variant selection, no geometry | 5 | wants simple boxes for layout work, without changing what anyone else sees | [18](18-variants.md) |

## Why the tutorial's order differs from the project's

We meet the parties in the order their work *depends* on each other, which is almost the project's order. Two exceptions: the manufacturer's representations (phase 1 in a real project) only appear in chapter 18, because the variant set is easier to understand once two printers share one type; and the twin integrator's work is spread across chapters 04 to 12, because the root layer comes with the first binding, but the client only makes sense once there are IDs to resolve.

## The hand-offs to watch

Most trouble in a multi-owner twin happens at a hand-off, where one party's change silently affects another's layer. This tutorial meets each of these:

* **Manufacturer → everyone.** Every printer references the same type, so a change there reaches all of them at once. The `StatusLight` and `Geometry` names are what the client and the representations rely on. *Chapters 01, 17 and 18.*
* **Layout planner → the integrations.** The binding layers are `over` specs on `/World/Shopfloor/Printer_01`, so they depend on the planner's prim names. *Chapters 03 and 04; chapter 18 shows the trade-off of moving bindings to the asset instead.*
* **Each integration → the twin integrator.** A new system means a new binding layer *and* an entry in `twin.usda`, the one file every integration touches. *Chapters 04 to 07.*
* **Fleet team → the edge.** The adapter copies IDs verbatim and maps fields, nothing more; the contract rejects any metric it doesn't declare. *Chapters 10, 11 and 15.*
* **Operations → every client.** The alarm is decided once at the edge, the colour once in the view, so console, dashboard and 3D scene agree. *Chapters 13 and 14.*
* **Asset owner → the fleet team.** A second printer is a new file on the OpenUSD side, but `PRN-02` must be added to the existing event in the base contract. *Chapter 17.*

!!! question "Discussion"
    Pick one row of the roles table. In your organization, which team would that be, which tool would they author it in, and would they accept owning an OpenUSD layer?
