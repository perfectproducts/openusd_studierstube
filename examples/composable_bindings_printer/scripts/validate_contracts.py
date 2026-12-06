"""Validate the tutorial's JSON contracts with the reference sample's own code.

Uses NVIDIA's composable-bindings reference sample v0.3.0
(https://github.com/NVIDIA-Omniverse/omniverse-labs/tree/main/samples/composable-bindings-reference-sample),
bundled in reference_sample/; --sample points at another checkout.
No service is started: the script imports the sample's configuration,
composition, adapter and edge modules and calls them directly.

    uv run scripts/validate_contracts.py
    uv run scripts/validate_contracts.py --sample <path>/composable-bindings-reference-sample

Checks:
  * every base contract loads (config.load_configuration - what `reference.py validate` runs);
  * the invalid contract of chapter 13 is rejected;
  * base + additions compose (composition.compose - what `configure --add` runs before
    switching), and a duplicate addition is rejected;
  * every adapter mapping is valid (json_source.validate_mapping);
  * every fixture record is accepted or rejected by the sample's Edge as the tutorial says;
  * scripts/offline_edge.py emits the same public event as the sample's Edge.
"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
C = HERE / "contracts"
sys.path.insert(0, str(HERE / "scripts"))
import offline_edge  # noqa: E402

results = []


def check(name, ok, detail=""):
    results.append((bool(ok), name, detail))
    print(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail else ""))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--sample", type=Path, default=HERE / "reference_sample",
                   help="reference sample folder (default: the bundled reference_sample/)")
    a = p.parse_args()
    sys.path.insert(0, str(a.sample.resolve() / "source"))
    from composable_bindings.reference import __name__ as _  # noqa: F401
    from composable_bindings.reference.composition import compose
    from composable_bindings.reference.config import load_configuration
    from composable_bindings.reference.json_source import adapt, validate_mapping
    from composable_bindings.reference.service import Edge
    version = (a.sample / "pyproject.toml").read_text(encoding="utf-8").split('version = "')[1].split('"')[0]
    check(f"reference sample version is 0.3.0 (found {version})", version == "0.3.0")

    for base in ("base_11", "base_13", "base_14", "base_17"):
        try:
            load_configuration(C / base)
            check(f"valid base contract: {base}", True)
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
            check(f"valid base contract: {base}", False, str(error))
    try:
        load_configuration(C / "invalid_13")
        check("invalid_13 rejected", False, "was accepted")
    except ValueError as error:
        check("invalid_13 rejected", True, str(error))

    def composed(base, *additions):
        return compose({"base": str(C / base), "view": None, "bindings": None,
                        "additions": [str(C / x) for x in additions]})

    cases = {
        "ch15": ("base_14", "extruder_15"),
        "ch16": ("base_14", "extruder_15", "erp_16"),
        "ch17": ("base_17", "extruder_15", "erp_17"),
    }
    configs = {"ch11": load_configuration(C / "base_11"), "ch13": load_configuration(C / "base_13"),
               "ch14": load_configuration(C / "base_14")}
    for name, (base, *additions) in cases.items():
        try:
            configs[name] = composed(base, *additions)
            source, bindings, view = configs[name]
            metrics = [m["name"] for e in source["events"] for m in e["metrics"]]
            labels = [f"{b['source']}/{b['id']}" for b in bindings["bindings"]]
            check(f"{name}: {base} + {' + '.join(additions)} composes", True, f"metrics={metrics} bindings={labels}")
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
            check(f"{name}: {base} + {' + '.join(additions)} composes", False, str(error))
    try:
        composed("base_14", "extruder_15", "extruder_15")
        check("adding the same fragment twice is rejected", False)
    except ValueError as error:
        check("adding the same fragment twice is rejected", True, str(error))

    mappings = {}
    for path in sorted((C / "adapters").glob("*.json")):
        try:
            mappings[path.stem] = validate_mapping(json.loads(path.read_text(encoding="utf-8")))
            check(f"valid adapter mapping: {path.name}", True)
        except ValueError as error:
            check(f"valid adapter mapping: {path.name}", False, str(error))

    # (chapter config, mapping, readings, expect accepted?)
    fixtures = [
        ("ch11", "print_farm", "ch10_print_farm.jsonl", True),
        ("ch11", "print_farm", "ch11_rejected.jsonl", False),
        ("ch11", "print_farm_extruder", "ch15_extruder.jsonl", False),  # undeclared before chapter 15
        ("ch11", "print_farm", "ch12_54.jsonl", True),
        ("ch11", "print_farm", "ch12_65.jsonl", True),
        ("ch13", "print_farm", "ch13_print_farm.jsonl", True),
        ("ch14", "print_farm", "ch14_print_farm.jsonl", True),
        ("ch15", "print_farm_extruder", "ch15_extruder.jsonl", True),
        ("ch16", "erp", "ch16_erp.jsonl", True),
        ("ch16", "print_farm_extruder", "ch16_spool_swap.jsonl", True),
        ("ch17", "print_farm", "ch17_print_farm.jsonl", True),
        ("ch17", "erp", "ch17_erp.jsonl", True),
    ]
    for config_name, mapping_name, readings, expected in fixtures:
        source, bindings, _view = configs[config_name]
        edge = Edge(source, bindings)
        assets = {(x["source"], x["id"]) for x in source["assets"]}
        events = {e["type"]: e for e in source["events"]}
        rules = {m["name"]: m["condition"]["above"] for e in source["events"] for m in e["metrics"]
                 if m.get("condition")}
        for number, line in enumerate((C / "readings" / readings).read_text(encoding="utf-8").splitlines(), 1):
            raw = adapt(json.loads(line), mappings[mapping_name])
            label = f"{config_name} {readings}#{number}"
            try:
                official = edge.transform(raw)
                accepted = True
            except (ValueError, KeyError) as error:
                official, accepted = None, False
                reason = str(error) or type(error).__name__
            check(f"{label} {'accepted' if accepted else 'rejected'} by the sample's Edge",
                  accepted == expected, "" if accepted else reason)
            if official is not None:
                ours = offline_edge.transform(raw, assets, events, rules)
                ours["data"]["resourceMetrics"][0]["scopeMetrics"][0]["scope"]["name"] = "reference-edge"
                check(f"{label} offline_edge output identical to the sample's", ours == official)

    # tutorial extension of the sample: text attributes are declared, short and verbatim
    source, bindings, _view = configs["ch16"]
    edge = Edge(source, bindings)
    good = adapt(json.loads((C / "readings" / "ch16_erp.jsonl").read_text(encoding="utf-8").splitlines()[0]), mappings["erp"])
    texts = {a["key"]: a["value"]["stringValue"]
             for a in edge.transform(good)["data"]["resourceMetrics"][0]["scopeMetrics"][0]["metrics"][0]["gauge"]["dataPoints"][0]["attributes"]}
    check("attributes travel verbatim on the data point", texts == {"quality": "good", "material": "PETG-CF", "order": "SO-2041"}, str(texts))
    for label, attributes in (("an undeclared attribute", {"erp.nextOrderFilament": {"colour": "black"}}),
                              ("an attribute of an undeclared metric", {"erp.purchasePrice": {"material": "PLA"}}),
                              ("a non-text attribute value", {"erp.nextOrderFilament": {"material": 42}})):
        try:
            edge.transform(dict(good, attributes=attributes))
            check(f"{label} is rejected", False, "was accepted")
        except ValueError as error:
            check(f"{label} is rejected", True, str(error))
    from composable_bindings.reference.config import validate_events
    contract = json.loads((C / "erp_16" / "events.json").read_text(encoding="utf-8"))
    contract["events"][0]["metrics"][0]["attributes"] = ["quality"]
    try:
        validate_events(contract)
        check("a reserved attribute name in the contract is rejected", False, "was accepted")
    except ValueError as error:
        check("a reserved attribute name in the contract is rejected", True, str(error))

    failed = [r for r in results if not r[0]]
    print(f"{len(results) - len(failed)} / {len(results)} contract checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
