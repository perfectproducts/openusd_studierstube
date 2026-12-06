# Composable Bindings Reference Sample (bundled copy)

This folder is a partial copy of NVIDIA's
[Composable Bindings Reference Sample](https://github.com/NVIDIA-Omniverse/omniverse-labs/tree/main/samples/composable-bindings-reference-sample),
version 0.3.0, from [NVIDIA-Omniverse/omniverse-labs](https://github.com/NVIDIA-Omniverse/omniverse-labs)
commit `4d41d90fe308c127242b2549731a800396cd80f1` (2026-11-18).

Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. Licensed under the Apache License 2.0, see [LICENSE](LICENSE).
The tutorial bundles it so that chapters 10–17 run without a separate `git clone`, and extends it in one place
(see *What the tutorial changed*).

## What is included

Only what the tutorial runs (`reference.py adapt | configure | validate | serve | console`):

| Path | Upstream content |
| --- | --- |
| `reference.py` | launcher, Python 3.9+, standard library only |
| `source/composable_bindings/` | service, edge, contract composition, adapter, recording |
| `source/clients/console_client/` | terminal console client |
| `config/bindings.json`, `examples/default/` | the sample's default configuration |
| `pyproject.toml`, `LICENSE` | version and license |

## What the tutorial changed

Version 0.3.0 is the tutorial's starting point. From chapter 15 on, the tutorial extends it with **text attributes**:
a metric may declare `"attributes": ["material", ...]`, an adapter mapping may map them from the native record, and the
edge adds them, verbatim, as attributes of the metric's OTLP data point, next to the sample's own `quality` attribute.
Every change is marked `Tutorial extension (not in upstream v0.3.0)` in the code:

| File | Change |
| --- | --- |
| `source/composable_bindings/reference/config.py` | metrics may declare `attributes`; names are checked (pattern, no reserved names such as `quality`) |
| `source/composable_bindings/reference/json_source.py` | mappings may have an `attributes` section; `adapt()` copies the mapped texts into the raw reading |
| `source/composable_bindings/reference/service.py` | `Edge.transform` accepts only declared attributes with text values (at most 256 characters) and emits them |
| `source/composable_bindings/reference/model.py` | decoded samples keep their attributes; the console prints them |

A configuration without `attributes` behaves exactly as upstream v0.3.0. No other file was changed.

## What is left out

The following upstream parts are **not** included: the Kit client and app
(`source/clients/extensions/`, `apps/`), the optional ovui dashboard (`source/clients/ovui_client/`,
`requirements-ovui.txt`) with its third-party license texts (`third_party_licenses/`, `THIRD_PARTY_NOTICES.md`),
the synthetic USD scene (`assets/`), the launch scripts, the other examples, documentation, screenshots
(`artifacts/`) and tests. Get them from the upstream repository.

To update the copy, check out a newer commit of the sample, copy the same paths again and carry the tutorial extension over; then run
`uv run scripts/validate_contracts.py` and check the tutorial's commands against the new version.
