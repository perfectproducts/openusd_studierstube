# 01 · The pump type

![Chapter 01 illustration](img/01.svg)

Both pumps in our loop are the same model. Before anyone plans a hall, the manufacturer describes that model once. Let's start there, with the one layer that knows nothing about our plant.

**You start with:** nothing. **You end with:** `checkpoints/01/pump_type.usda`.

## Write the product type

```usda title="checkpoints/01/pump_type.usda"
--8<-- "two_pump_bindings/checkpoints/01/pump_type.usda"
```

Three things to notice:

* `/StratosGIGA2` is a `component`: a model that will be referenced as one unit.
* The geometry is a box. In the full hall this layer is the manufacturer's SimReady asset; here it's a stand-in.
* The only identity is the **product type**, `sourceIds.wilo_product`, with `kind = "type"`. It says which *model* this is, never which *unit*.

That last point is the same rule as the printer's [chapter 02](../composable_bindings_printer/02-physical-identity.md): a type carries no individual identity, because every pump of this model will reference it.

```text
--8<-- "two_pump_bindings/outputs/01_type.txt"
```

## Two kinds of IDs in one dictionary

From here on, every ID lives under `assetInfo.sourceIds.<system>`, the convention of the reference sample. This repository adds one small extension: a `kind` field, `"type"` or `"instance"`, so a reader can tell a product-type ID from a physical-unit ID without parsing URLs. The sample's matching code only reads `.id` and ignores `kind`.

## Try it yourself

```powershell
uv run scripts/inspect_scene.py checkpoints/01/pump_type.usda --tree 3 --ids
```

<a href="../files/checkpoints/01/pump_type.usda" download>pump_type.usda</a>

## Where we are

We have one pump model, with geometry and a type ID. Next, let's put two of them into a hall.

!!! question "Discussion"
    A manufacturer's product ID and a plant's equipment tag both "identify the pump". Which one changes when a pump is replaced by an identical new unit?
