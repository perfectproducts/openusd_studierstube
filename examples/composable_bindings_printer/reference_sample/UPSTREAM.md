# Composable Bindings Reference Sample (bundled copy)

This folder is an unmodified partial copy of NVIDIA's
[Composable Bindings Reference Sample](https://github.com/NVIDIA-Omniverse/omniverse-labs/tree/main/samples/composable-bindings-reference-sample),
version 0.3.0, from [NVIDIA-Omniverse/omniverse-labs](https://github.com/NVIDIA-Omniverse/omniverse-labs)
commit `4d41d90fe308c127242b2549731a800396cd80f1` (2026-11-18).

Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. Licensed under the Apache License 2.0, see [LICENSE](LICENSE).
The tutorial bundles it so that chapters 10–17 run without a separate `git clone`.

## What is included

Only what the tutorial runs (`reference.py adapt | configure | validate | serve | console`):

| Path | Upstream content |
| --- | --- |
| `reference.py` | launcher, Python 3.9+, standard library only |
| `source/composable_bindings/` | service, edge, contract composition, adapter, recording |
| `source/clients/console_client/` | terminal console client |
| `config/bindings.json`, `examples/default/` | the sample's default configuration |
| `pyproject.toml`, `LICENSE` | version and license |

No file was changed. The following upstream parts are **not** included: the Kit client and app
(`source/clients/extensions/`, `apps/`), the optional ovui dashboard (`source/clients/ovui_client/`,
`requirements-ovui.txt`) with its third-party license texts (`third_party_licenses/`, `THIRD_PARTY_NOTICES.md`),
the synthetic USD scene (`assets/`), the launch scripts, the other examples, documentation, screenshots
(`artifacts/`) and tests. Get them from the upstream repository.

To update the copy, check out a newer commit of the sample and copy the same paths again; then run
`uv run scripts/validate_contracts.py` and check the tutorial's commands against the new version.
