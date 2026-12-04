---
hide:
  - toc
---

# 13 · The digital product passport

![Chapter 13 illustration](img/13.svg)

!!! abstract "In the project: Pump manufacturer, for service and operations · phases 1, 3 and 6"
    The manufacturer creates the type passport with the product and a serial passport with each delivered unit. Operations reads them, for example for a carbon report. When service installs a new unit, the manufacturer has to supply its passport, and until then, the twin can only say "unresolved". See [who brings what](00-who-brings-what.md).

In chapter 12 a pump was replaced, and only one key changed: `sourceIds.wilo_asset`, the physical unit. That key leads somewhere: to the unit's **Digital Product Passport (DPP)**, the record the EU's Ecodesign for Sustainable Products Regulation (ESPR) makes mandatory, product group by product group. Let's follow it. We'll build a small passport in OpenUSD from the industry's submodel templates, and join it to the pumps in our scene.

**You start with:** `checkpoints/12/`. **You end with:** `checkpoints/13/` with a `passport/` folder.

## Why submodel templates

The ESPR prescribes no format. It asks for open, interoperable, machine-readable data behind the link on the product. What it doesn't provide is a shared vocabulary: what "serial number" or "carbon footprint" *means*, so that two manufacturers' passports can be read by the same tool.

That vocabulary exists. The Industrial Digital Twin Association (IDTA) publishes **submodel templates** for the Asset Administration Shell (AAS): Digital Nameplate, Technical Data, Handover Documentation, Carbon Footprint and more. Each fixes a structure and gives every element a globally unique **semantic ID**, an IRI or an ECLASS/IEC 61360 IRDI. A serial number is `0112/2///61987#ABA951#009`, whatever it's called in a file.

The templates are the reusable part of the AAS, and they don't need an AAS server. This chapter follows the native OpenUSD route of SyncTwin's "One Pump, One Passport" project, where each template becomes an OpenUSD layer:

| AAS | OpenUSD |
|---|---|
| Asset Administration Shell | a root `Scope` prim, identity in `customData.aas` and `assetInfo.sourceIds` |
| `derivedFrom` (instance → type) | the serial's root `specializes` a class prim that references the type layer |
| Submodel template | its own layer of `over` prims: semantics and declared attributes, **no values** |
| Submodel, collection | a child `Scope` that `specializes` its template prim |
| Property, file | a typed attribute `aas:<idShort>` (`string`, `double`, `asset` …) |
| Multi-language property | one attribute per language, `aas:<idShort>:<lang>` |
| List of unnamed items | `t0, t1 …` in the type, `s0, s1 …` in a serial, so a serial's items add to the type's |

The project implements eight submodels and serves the same passport both as an AAS (Eclipse BaSyx) and as OpenUSD layers, with tests proving both hold identical values and provenance. Its generator isn't public. Here we build the pattern ourselves for three templates, with **synthetic values**:

| Template | On the type | On each serial |
|---|---|---|
| Digital Nameplate, IDTA 02006 3.0 | manufacturer, designation, article number, CE marking | serial number, date of manufacture, ID-link marking |
| Carbon Footprint, IDTA 02023 1.0 | a type-average footprint, 312 kg CO2e | SN-A1001 only: its own 309 kg CO2e |
| Provision of Simulation Models, IDTA 02005 1.1 | the pump FMU and how it is parametrised | the unit's own `.ssv` parameter set |

## Three kinds of layer

### A template layer: meaning, no values

```usda title="checkpoints/13/passport/templates/IDTA_02023-1-0_CarbonFootprint.usda"
--8<-- "two_pump_bindings/checkpoints/13/passport/templates/IDTA_02023-1-0_CarbonFootprint.usda"
```

Every prim is an `over`, every attribute is declared with its semantic ID, value type and unit, and nothing has a value. The Nameplate and Simulation Models templates follow the same pattern.

### The type layer: what every unit of the model shares

```usda title="checkpoints/13/passport/type/StratosGIGA2_2204744_type.usda (excerpt)"
--8<-- "two_pump_bindings/checkpoints/13/passport/type/StratosGIGA2_2204744_type.usda:1:65"
```

Each submodel and collection `specializes` a local prim such as `/_IDTA_02023_ProductCarbonFootprint`. At the end of the file, those local prims are `over`s that reference the template layer. That is where each element gets its meaning. The carbon footprint is a list item named `t0`.

### A serial layer: only what differs

```usda title="checkpoints/13/passport/instances/StratosGIGA2_2204744_SN-A1002.usda (excerpt)"
--8<-- "two_pump_bindings/checkpoints/13/passport/instances/StratosGIGA2_2204744_SN-A1002.usda:1:73"
```

SN-A1002's layer holds its serial number, date, its ID-link marking (`s0`) and its own parameter file, and nothing else. It has **no carbon footprint of its own**. Its root `specializes` the class prim `_StratosGIGA2_2204744`, which references the type layer.

## See how it composes

```mermaid
flowchart TB
  S["instances/…SN-A1002.usda<br/>/SN_A1002 · serial values"]:::new -. "specializes (weakest)" .-> C["class _StratosGIGA2_2204744"]
  C -. reference .-> T["type/…_type.usda<br/>type values"]
  S -- "Nameplate specializes" --> O["over _IDTA_02006_Nameplate"]
  T -- "Nameplate specializes" --> O
  O -. reference .-> N["templates/IDTA_02006…Nameplate.usda<br/>semantic IDs, no values"]
  classDef new stroke:#2563eb,stroke-width:3px
```

Three design decisions carry it:

* **`specializes` for `derivedFrom`.** It's USD's weakest composition arc. Whatever the serial authors wins, and everything else comes from the type, recognisably as inherited. That's exactly the fallback a passport needs, and the AAS has to program it in every client.
* **Template prims are `over`s, and so are the local prims that reach them.** Nothing there is ever defined, so `Stage.Traverse()` on a serial's stage visits only its root, `/SN_A1002`. The class prim and the template prims stay out of the way. (The project also reports that `class` template prims hid inherited elements in its layout. In this tutorial's smaller layout, switching them to `class` changed nothing, so we only claim what we tested.)
* **Templates never hold values.** We tried it: with a value put into the Nameplate template, every serial showed the template's `ManufacturerName` instead of the type's, while the serial's own fields still won. A template value doesn't fill gaps; it overrides the product type. `validate_examples.py` runs this experiment.

## Where each field gets its value and its meaning

Because value and meaning live in different layers, USD can say for every field where each came from. `passport.py fields` reads SN-A1002's composed passport and asks each attribute's property stack: the first layer with a value is where the value comes from, and the first layer with a semantic ID is where the meaning comes from.

--8<-- "two_pump_bindings/outputs/13_fields_table.md"

??? example "The full output, with layer paths and semantic IDs"

    ```text
    --8<-- "two_pump_bindings/outputs/13_fields.txt"
    ```

* The **serial number** is the unit's own; its meaning comes from the Nameplate template.
* The **carbon footprint of 312 kg** comes from the type layer, because SN-A1002 has none, and it is marked *inferred*. Its meaning still comes from the Carbon Footprint template, unit included.
* The **markings add up**: the type's CE marking `t0` and the serial's ID-link marking `s0` both appear. Had both been named `0`, the serial's marking would have replaced the type's instead of joining it.
* The **parameter file** is the unit's own: `sim/params/SN-A1002.ssv`, the same file the co-simulation in chapter 14 uses for this unit.

## From the pump in the scene to its passport

The join needs no new identity in the scene. Chapter 04 already gave each pump `sourceIds.wilo_asset`, and each serial passport carries the same ID as its `globalAssetId`. `passport.py join` walks the scene, groups placements by BMS device (so the P&ID symbol doesn't count a second pump), and looks up each unit's passport:

```text
--8<-- "two_pump_bindings/outputs/13_join.txt"
```

This is the carbon roll-up from the project, on our scene: 309 kg CO2e if only units' own values count, 621 kg with SN-A1002's type value filled in and flagged. A sustainability report should show both, and say which pump is missing a value.

On the serviced scene from chapter 12, slot P-101 holds SN-A1003, which has no passport:

```text
--8<-- "two_pump_bindings/outputs/13_join_serviced.txt"
```

*Unresolved* is not the same as *no value*: SN-A1002 has a passport without its own footprint, while SN-A1003 has no passport at all. The live binding (`bms`) is unaffected either way. The BMS still reports for slot P-101, and chapter 12 showed it survives the replacement.

## Check the rules

```text
--8<-- "two_pump_bindings/outputs/13_rules.txt"
```

`validate_examples.py` asserts the same rules, plus the fallback values, the additive lists, the merged identities and the join.

## Try it yourself

```powershell
uv run scripts/passport.py fields checkpoints/13/passport/instances/StratosGIGA2_2204744_SN-A1002.usda
uv run scripts/passport.py fields checkpoints/13/passport/instances/StratosGIGA2_2204744_SN-A1001.usda
uv run scripts/passport.py join checkpoints/13/two_pump_bindings.usda --passports checkpoints/13/passport
uv run scripts/passport.py rules checkpoints/13/passport
```

The layers are generated by `scripts/passport_layers.py`. Add a template (Handover Documentation, IDTA 02004) the same way: a template layer, local `over` prims in each passport layer, and values only where they belong.

<a href="../files/checkpoints/13/passport/templates/IDTA_02023-1-0_CarbonFootprint.usda" download>Carbon Footprint template</a> · <a href="../files/checkpoints/13/passport/type/StratosGIGA2_2204744_type.usda" download>type layer</a> · <a href="../files/checkpoints/13/passport/instances/StratosGIGA2_2204744_SN-A1002.usda" download>SN-A1002 layer</a>

!!! warning "Synthetic values, borrowed identifiers"
    Every value in these layers is synthetic: manufacturer name, designation, dates, footprints. The semantic IDs are the IDTA identifiers as used by the "One Pump, One Passport" project, for the subset shown here. Check them against the published templates before any non-demo use. The `kind`, `role` and `aas:` naming conventions are local, not an OpenUSD or IDTA standard.

## Where we are

Each pump now leads to its passport, through the same kind of key the live binding uses: an ID on the prim, issued by its owner. The templates give the passport a shared meaning without an AAS server, and composition gives the type fallback and the provenance of every field. Let's finish with the two branches of the repository that produce the data and serve real passports.

!!! question "Discussion"
    The manufacturer owns the passport; the operator owns the scene. After the replacement in chapter 12, who should create SN-A1003's passport layer, and who should update `as_serviced.usda`? What if one happens without the other?
