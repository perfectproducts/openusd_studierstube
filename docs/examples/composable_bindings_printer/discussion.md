---
hide:
  - toc
---

# Appendix · Discussion points

Every chapter ends with a discussion question. Here they are in one place, each with some possible answers. Most of them have no single right answer: they depend on your organization, your systems and who owns what. Try your own answer first, then open the box.

## Before Part 1

### 00 · Who brings what, when and why

!!! question "Discussion"
    Pick one row of the roles table. In your organization, which team would that be, which tool would they author it in, and would they accept owning an OpenUSD layer?

??? note "Possible answers"
    - **Product asset (chapter 01):** often the product or mechanical design team, authoring in CAD and exporting through a converter. They own the source model, but rarely want to own the OpenUSD file by hand. A conversion pipeline owns it for them.
    - **Fleet, ERP or maintenance binding (chapters 04–06):** the integration or IT team of each system. Such a layer is a few lines, so it is usually generated from the source system (an export job, a sync service) and nobody edits it by hand.
    - **Layout (chapter 03):** the layout or facility planner, in a planning tool that can write OpenUSD, or through a script that turns the planning tool's export into `shopfloor.usda`.
    - A team that refuses to "own an OpenUSD layer" usually accepts owning **an export**. Who owns the layer can then be settled in the pipeline: the team owns the data, and a job they control writes the layer.

[Back to chapter 00](00-who-brings-what.md)

## Part 1 · OpenUSD first

### 01 · Reusable product asset

!!! question "Discussion"
    Which properties belong to every printer of this model, and which only look shared because we have only one printer so far?

??? note "Possible answers"
    - **Shared by every printer of the model:** geometry, materials, dimensions, the model or type name, the manufacturer, the representations of chapter 18, and the attachment points such as the status light.
    - **They only look shared:** serial number, colour or customer-specific options, installed firmware, fitted accessories (another nozzle, an enclosure), calibration offsets, and of course every source ID and every placement.
    - A useful test is to imagine the second printer arriving. Anything you would have to change for it does not belong in `printer_type.usda`. Chapter 17 runs exactly this test.

[Back to chapter 01](01-product-asset.md)

### 02 · Individual physical identity

!!! question "Discussion"
    Which other facts are "per physical printer" (purchase date, firmware, location)? Which of them should be authored in OpenUSD at all, and which should stay in their source system?

??? note "Possible answers"
    - **Per printer:** serial number, purchase date, warranty end, firmware version, owner or cost centre, maintenance history, location, accessories.
    - **Authored in OpenUSD:** facts the scene needs to *find* and *show* the printer, that is the serial number and the source IDs, plus the location, which in OpenUSD is the placement in the layout (chapter 03) rather than an attribute.
    - **Kept in the source system:** facts that change on their own schedule or have a legal owner. Purchase date and cost centre belong to the ERP, firmware to the fleet manager, and history to the maintenance system. The twin holds the key to look them up (`sourceIds`), not a copy that goes stale.
    - Borderline cases are facts that rarely change but that a viewer wants to show, like the firmware version. If you do cache one, author it in a layer that the source system's pipeline owns and regenerates.

[Back to chapter 02](02-physical-identity.md)

### 03 · Spatial context

!!! question "Discussion"
    The reference target is `/Printer` (via `defaultPrim`), but the prim on the shop floor is named `Printer_01`. Which of the two names would an ERP or fleet system ever know?

??? note "Possible answers"
    - **Neither.** Both are OpenUSD names. `/Printer` is the asset's internal root, and `Printer_01` is the name the layout planner chose. An ERP knows its asset number, a fleet manager its device ID, and the serial number is printed on the machine.
    - That is why identity is authored as data (`serialNumber`, `sourceIds`) and not encoded in prim names or paths. Prim names are for humans and for composition, and the planner can rename them.
    - Some pipelines still name prims after an ID for convenience. That is fine, as long as nothing *resolves* by it: chapter 07 shows what happens when a path changes.

[Back to chapter 03](03-spatial-context.md)

### 04 · First external identity

!!! question "Discussion"
    The fleet layer refers to `/World/Shopfloor/Printer_01`, a path in *this* shop-floor scene. What happens to the binding if the printer is moved to another hall? (Chapter 07 tests it.)

??? note "Possible answers"
    - If the move renames or reparents the prim, the `over` in `fleet_binding.usda` no longer lands on the printer. It creates an orphan, undefined `over` at the old path, the printer silently loses its fleet ID, and **no error** is raised.
    - A move that only changes the transform (the same prim path, new coordinates) does not affect the binding at all.
    - Remedies: generate the binding layers together with the layout, so a move rewrites both; validate after every layout change that each bound prim is still defined ([`validate_examples.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/validate_examples.py) does this); or author the binding where it travels with the printer, on the physical asset itself (chapter 18 shows that alternative).

[Back to chapter 04](04-fleet-identity.md)

### 05 · Second external identity

!!! question "Discussion"
    The ERP layer is stronger than the fleet layer. Does that order matter today? When would it start to matter, and who should decide it?

??? note "Possible answers"
    - **Today, no.** The two layers author different leaves (`sourceIds.erp` and `sourceIds.print_farm`), so they merge and neither overrides the other.
    - **It starts to matter** when two layers author the same leaf. Examples: both claim `sourceIds.print_farm.id`, both set `serialNumber`, or one system starts writing another system's dictionary. Then the stronger layer wins silently.
    - **Who decides:** whoever owns `twin.usda`, the file that lists the sublayers, ideally following a rule agreed by the system owners (for example, "the system of record for a field is strongest"). A better rule is that each system writes only its own dictionary, so the order never needs to matter, and a check fails if it ever does (chapter 07).

[Back to chapter 05](05-erp-identity.md)

### 06 · Third external identity

!!! question "Discussion"
    Who should own `twin.usda`, the one file that every new integration touches? What would a team need to agree on before adding a fourth system?

??? note "Possible answers"
    - **Owner:** a platform or digital-twin team that is not one of the integrated systems. It plays a role like the owner of a shared build configuration or an API gateway. Changes come in as reviewed pull requests.
    - **To agree on before a fourth system:**
        - the dictionary name (`sourceIds.<system>`) and that it is unique;
        - what the ID means, and which source issues it;
        - that the new layer writes only its own dictionary;
        - where it goes in the sublayer order;
        - who generates and regenerates the layer;
        - what happens when the system is retired (mute it, then remove it).
    - Some teams avoid one shared file altogether: each system's layer is discovered from a folder or a manifest, and `twin.usda` is generated. The agreement then moves into the naming rules.

[Back to chapter 06](06-maintenance-identity.md)

### 07 · Inspect and mute layers

!!! question "Discussion"
    A conflict produced no error, only a different value. Where in your pipeline would you detect that two integrations claim different IDs for the same system?

??? note "Possible answers"
    - **In CI, before a layer is published.** A validator composes the stage and walks each prim's `GetPrimStack()`. If more than one layer authors the same `sourceIds.<system>.id` with different values, the check fails. [`inspect_bindings.py --stack`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/inspect_bindings.py) shows the raw material for such a check.
    - **At ingestion time:** the job that generates a binding layer checks that its dictionary does not already exist in another layer.
    - **At runtime, as a safety net:** the live client compares the composed ID with what the source system reports, and alerts when an event's ID resolves to an unexpected prim.
    - Prevention is cheaper than detection: when each integration may write only its own dictionary, a conflict becomes a rule violation that a linter catches.

[Back to chapter 07](07-inspect-and-mute.md)

### 08 · Resolve identities generically

!!! question "Discussion"
    The key is `(system, id)`, not just `id`. Find two plausible systems in your company that could issue the same ID text for different things.

??? note "Possible answers"
    - Two ERP instances, for example after an acquisition, both numbering assets from `10001`.
    - A maintenance system's work order `4711` and an ERP's asset `4711`.
    - A fleet manager's device `PRN-01` at site A and another site's fleet manager with its own `PRN-01`.
    - Short sequential IDs (`1`, `2`, `3`) in a test system and in production.
    - In each case the ID text alone would bind the event to the wrong printer, without an error. The system part of the key is what keeps them apart. If one "system" in fact has several instances, make the instance part of the system name (`erp_de`, `erp_us`).

[Back to chapter 08](08-resolve-identities.md)

### 09 · Temporary state in a session layer

!!! question "Discussion"
    If transient values are never saved, how would you show "the temperature at 14:32 yesterday"? (Hint: that is a question for the source system's history, not for OpenUSD. See [Architecture](architecture.md).)

??? note "Possible answers"
    - Ask a **time-series store** (a historian, InfluxDB, Azure Data Explorer and similar) for the value of `(print_farm, PRN-01)` at that time. The page [Publish once, consume many](consumers.md) builds a small one, [`scripts/historian.py`](https://github.com/perfectproducts/openusd_studierstube/blob/main/examples/composable_bindings_printer/scripts/historian.py), and asks it exactly this question. Then author it into the session layer exactly as a live value would be, and the viewer shows it in the same place.
    - The resolution is the same as for live data: the composed `sourceIds` give the key, and the history store gives the value. OpenUSD stays the spatial and identity model, not a database.
    - OpenUSD time samples could hold a recorded period for a replay or a video, but that is a derived, exported artifact, not the system of record.

[Back to chapter 09](09-session-state.md)

## Part 2 · Connect to the physical world

### 10 · Fleet adapter

!!! question "Discussion"
    The adapter copies `PRN-01` verbatim. What would break if it "helpfully" translated fleet IDs to ERP IDs?

??? note "Possible answers"
    - The event would then claim to come from the fleet manager but carry an ERP ID. It would resolve against `sourceIds.print_farm` and match nothing, or worse, match a different printer whose fleet ID happens to equal that ERP number.
    - The adapter would contain a second, hidden mapping table. That table is exactly what composable bindings remove: the mapping is already in the scene, authored by the system owners, and the adapter's copy would drift from it.
    - Provenance is lost: nobody could tell any more which system issued the ID, and a fix in the ERP would need a release of the adapter.

[Back to chapter 10](10-fleet-adapter.md)

### 11 · Measurement contract

!!! question "Discussion"
    The contract rejects `PRN-07`. Should a scene that contains a prim with `sourceIds.print_farm.id = PRN-07` be considered broken, or just unbound?

??? note "Possible answers"
    - **Just unbound** is the usual answer: the scene and the contract have different owners and lifecycles. A printer may be in the layout before it is commissioned in the live system, or after it has been retired from it. The prim then simply receives no live data.
    - **Broken**, if your rule is "every ID in the twin must be known to its system". That is a reasonable consistency check for a production twin, but it should be a *report* (a warning in CI or a dashboard), not a composition error.
    - In either case, do not silently "fix" it from one side. The question is who is wrong, the layout or the contract, and only the two owners can answer it.

[Back to chapter 11](11-measurement-contract.md)

### 12 · Connect event to stage

!!! question "Discussion"
    Clearing stale state is a choice. Name a situation where *keeping* the last value (marked stale) would be the better behavior.

??? note "Possible answers"
    - **The connection drops, but the binding still holds.** If the network or the edge goes away for a minute, showing "last 61 °C, 2 min ago" in grey is more useful than showing nothing. That case differs from the chapter's case, where the *binding* is gone and the value no longer belongs to any prim.
    - **Slowly changing values**, such as a filament level or a counter, whose last reading stays meaningful for a long time.
    - **Safety or alarm values.** An operator should see that an alarm *was* active when the data stopped, not have it disappear.
    - Keeping a value always needs an explicit marker (a timestamp or a `stale` flag), so that no one mistakes it for live data.

[Back to chapter 12](12-event-to-stage.md)

### 13 · Operational knowledge

!!! question "Discussion"
    The OpenUSD client receives `alarm: no` at exactly 60 °C. Why is it important that the client does not compute `value >= 60` itself?

??? note "Possible answers"
    - The rule is **strictly above** 60 at the edge. A client computing `>= 60` would show an alarm that the console and every other client do not show, and operators would see two different truths about the same reading.
    - The threshold has an owner, operations. When they change it in `rules.json`, every client follows at once. Copied logic would have to be found and changed in each client, and one would be missed.
    - The alarm carries **provenance** (`rule: above`, `threshold: 60`), so a decision can be audited. A locally computed alarm has none.
    - Floating-point edge cases, units (°C or K) and hysteresis are decided once, in one place.

[Back to chapter 13](13-alarm-rule.md)

### 14 · Presentation knowledge

!!! question "Discussion"
    A color-blind operator, a night-shift dashboard and a VR walkthrough want different palettes. Which file changes for each, and which stays shared?

??? note "Possible answers"
    - **Changes:** a separate `view.json` (or a display entry) per audience, with its own colours. The colour-blind palette uses, for example, blue to orange instead of green to red. The night shift uses low-luminance colours. VR might use emissive materials or larger indicators.
    - **Stays shared:** the measurement contract, `rules.json` with the alarm decision, every OpenUSD identity and asset layer, and the live values in the session layer. Each audience shows the *same* decision differently.
    - On the OpenUSD side, each client writes its colours into its own private presentation layer, so the three views can run at the same time on the same scene without seeing each other's colours.

[Back to chapter 14](14-presentation.md)

### Publish once, consume many

!!! question "Discussion"
    The historian stores readings by binding key, not by prim path. A year from now, `Printer_01` has been moved to another hall and renamed. Can you still find its readings from today? What would break if the historian had stored prim paths instead?

??? note "Possible answers"
    - **Yes.** The key `(print_farm, PRN-01)` is the fleet manager's own name for the machine. It doesn't change when the layout moves or renames a prim. Wherever the printer stands, its composed `sourceIds` still give `(print_farm, PRN-01)`, and the historian finds every reading under it.
    - **With prim paths**, the history would be split: readings up to the move under `/World/Shopfloor/Printer_01`, later ones under the new path, and nothing to connect the two except a hand-kept table of moves. Worse, a new printer placed at the old path would inherit the old printer's history.
    - The historian would also depend on one particular scene. A second scene with another layout, or the same printer in a lab scene (chapter 18), would need its own copy of the history.
    - The limit: the key is only as stable as the source's ID. If the fleet manager re-issues `PRN-01` to a replacement machine, the history mixes two printers. The fleet manager owns that decision, and the serial number (chapter 02) helps to tell the two apart.

[Back to Publish once, consume many](consumers.md)

## Part 3 · Extend by composition

### 15 · Additional measurement

!!! question "Discussion"
    What would you have to do if the *threshold* of the chamber rule should differ per site? Is that a fragment, a base edit or something the sample does not support?

??? note "Possible answers"
    - **Not a fragment.** Fragments are strictly additive. A second rule for the same metric would be a duplicate and is rejected, and nothing can be overridden.
    - **A base edit per site:** each site runs its own edge with its own base configuration, and the sites differ only in `rules.json`. That works with the sample as it is, at the cost of keeping several bases in sync.
    - **A per-site override mechanism**, where one rule has different parameters per site, is something the sample does not support. You would have to build it, and decide who owns the site values.
    - On the OpenUSD side, nothing changes in any case: the client shows the alarm the edge decided.

[Back to chapter 15](15-additional-measurement.md)

### 16 · Second information system

!!! question "Discussion"
    Muting `erp_binding.usda` would make ERP events unmatched in OpenUSD but still visible in the console. Is that the right failure mode for order data?

??? note "Possible answers"
    - **Yes, mostly.** The 3D view is a convenience, not the system of record. Losing the spatial link is visible and harmless: the data itself is not lost or changed, and the ERP and the console remain correct.
    - **But it must be noticed.** An unmatched event should be counted and reported, not dropped quietly. Otherwise the worker at the printer never sees that the next order needs another material, and finds out when the print fails.
    - **The opposite failure would be worse:** an ERP event bound to the *wrong* printer, through a translated or guessed ID, would ask for a spool change on the wrong machine, and the right one would print the order with the wrong material. "No match" is the safe failure, "wrong match" is not.
    - Some organizations still want a hard failure for production-critical data, for example blocking a release when a bound system's layer is muted.

!!! question "Discussion"
    Where should the check "loaded material = material of the next order" run: in the edge, in the ERP, in the fleet manager, or in a consumer of the composed twin? Who would have to know that `PRN-01` and `EQ-4711` are the same printer in each case?

??? note "Possible answers"
    - **Not in the edge.** Its rules look at one metric of one event. It sees `PRN-01` and `EQ-4711` as two unrelated keys, and teaching it otherwise would put an ID table into the edge.
    - **In the ERP or the fleet manager**, each would need the other system's data *and* the ID mapping: a new point-to-point integration, exactly what the star avoids.
    - **In a consumer of the composed twin**, such as a worker's tablet or the 3D view, both values are attributes of one prim. The mapping is the composition of two binding layers, maintained once by the integrations that own them. That is the natural place.
    - If the result matters to other consumers too (a historian, a planning board), the consumer can publish it as a new event of its own, for example `printer.readyForNextOrder`. Then it is decided once and recorded once, like every other value.

[Back to chapter 16](16-second-system.md)

### 17 · Second physical printer

!!! question "Discussion"
    Chapter 17 is *same type, different entities*. Chapter 18 will be *same entity, different representations*. Which OpenUSD mechanism would you pick for each before reading on?

??? note "Possible answers"
    - **Same type, different entities:** a **reference** to a shared type, with per-instance opinions (identity, placement) layered on top. That is what chapter 17 does. With many identical printers you could add **instancing** for the geometry, keeping identities on the non-instanced parent.
    - **Same entity, different representations:** a **variant set** on the type (`representation = detailed | simplified | simulation`). The identity stays on the prim, and only the selection changes. Payloads for the heavy variants help when not every representation should be loaded.
    - Inherits or specializes could also share opinions across entities, but they are about broadcasting edits to a class, not about a reusable asset.

[Back to chapter 17](17-second-printer.md)

### 18 · Alternative representations

!!! question "Discussion"
    The selection lives in `planning_view.usda`. Could a *measurement* ever legitimately choose a representation (for example "show the collision proxy while the printer is in an alarm state")? Where would that logic live?

??? note "Possible answers"
    - **Yes, as presentation.** "Highlight the printer in an alarm state" is a display decision, just like a status colour. It belongs to the client that presents the stage.
    - **Where:** in the client, driven by the alarm gauge the edge already emits, and written into the **session layer** (or the presentation layer), never into `planning_view.usda` or the asset. That way it disappears when the client closes, and the planner's selection underneath stays intact.
    - **Configured, not coded:** ideally the mapping "alarm, then representation X" sits next to the colours in `view.json`, owned by whoever owns presentation. The sample does not support that today, so it would be an extension.
    - Be careful with heavy switches: changing a variant can recompose and load a lot. A colour or a visibility toggle is cheaper than swapping representations every few seconds.

[Back to chapter 18](18-variants.md)
