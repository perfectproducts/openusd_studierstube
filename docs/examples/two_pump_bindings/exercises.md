---
hide:
  - toc
---

# Hands-on recap

A final exercise across the tutorial. Write down your prediction **before** running each step. Work in `examples/two_pump_bindings` with `TWO_PUMP_REPO` set.

## A · The scene (no repository needed)

| # | Do | Predict, then check |
|---|---|---|
| A1 | `uv run scripts/inspect_scene.py checkpoints/05/two_pump_bindings.usda --ids` | How many prims carry a `bms` ID? How many pumps are there? *(4 prims; 2 pumps and 1 CDU)* |
| A2 | add `--mute as_built.usda` | Which prims keep a `bms` ID? *(only the CDU, from the overlay)* |
| A3 | `--stack /AIF/Schematics/FWS_PID/P_101_sym` | Which layers contribute to the symbol? *(as_built, schematics)* |
| A4 | Open `checkpoints/12/two_pump_bindings_serviced.usda` with `--ids` | Which key changed on P_101 and on the symbol, and which didn't? *(wilo_asset → SN-A1003; bms unchanged)* |

## B · The live half

| # | Do | Predict |
|---|---|---|
| B1 | `uv run scripts/pipeline.py scan --t 60` | P-101's flow in L/min, just before the load step? *(check: m³/h × 16.67)* |
| B2 | `uv run scripts/pipeline.py transitions --csv <a copy of results.csv with the alarm column set to 0>` | Which codes remain? *(F101 disappears. W201 and A301 still fire: the CSV still has P-102 starting and the supply overshooting. A replay reports what was recorded; it is not a controller.)* |
| B3 | Edit a copy of `examples/two_pump/rules.json` in `$TP` to 320.15 K and run `transitions` against it | Does A301 still fire? *(yes: the peak is 326.9 K)* |
| B4 | `uv run scripts/live_run.py --speed 60` | Same four transitions as at 30x? Same event IDs? *(same transitions; new run ID, same CSV times)* |

## C · The binding under change

1. Copy `checkpoints/12` to a scratch folder. In `as_planned.usda` **and** `as_built.usda`, rename `P_101` to `P_101A` by hand.
2. Run `uv run scripts/pipeline.py usd --t 190 --stage <scratch>/two_pump_bindings.usda`. Is P-101 still bound? Is the symbol still red? *(yes and yes: both owners moved)*
3. Undo the change in `as_built.usda` only and run again. *(the 3D pump is unbound; only the symbol is red)*

## D · The passport

1. Run `uv run scripts/passport.py fields` on SN-A1001's passport. Which fields are the unit's own? *(serial number, dates, the ID-link marking, its parameter file and its own footprint `s0`)*
2. Copy `checkpoints/13/passport` to a scratch folder and add a carbon footprint `s0` of 315 kg to SN-A1002's layer. Run `join` again. *(own values only: 624 kg, no gaps; with fallback: 624 kg)*
3. Write a passport layer for SN-A1003 by copying SN-A1002's and changing serial, IDs and date. Run `join` on the serviced scene. *(SN-A1003 resolves; its footprint is inherited from the type and flagged)*

## Reflection

* Pick one hand-off from [chapter 00](00-who-brings-what.md). What would a check in your pipeline look like that catches it going wrong? *(for example: compose the hall without the overlay; compare as_built's `over` paths with the prims as_planned defines)*
* Point to the single place where "fws-bms:device/3001 is this CDU" is recorded. *(the overlay's `over CDU_01`)*
* Which steps today needed new code in the integration core? *(none: the edge, bus and matching modules are the sample's, unchanged)*
* What would you need for production? Authenticated transport, a durable outbox, a BMS history query and passport sources, none of which are in scope here.
