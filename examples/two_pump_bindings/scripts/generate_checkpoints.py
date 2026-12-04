"""Write the cumulative OpenUSD checkpoints checkpoints/01 ... checkpoints/14.

The scene is the public minimal stand-in of the two-pump example
(perfectproducts/two-pump-bindings, usd/minimal/AIF_Hall1_minimal.usda): same prim
paths, same SYNTHETIC identifiers, box geometry. Here it is split into the layers
that different owners contribute in the full AI-factory hall:

    pump_type.usda      manufacturer      the pump product type (wilo_product, geometry)
    as_planned.usda     plant planner     hall layout, placement, aif_location, role
    schematics.usda     P&ID drafter      the P-101 symbol in the schematic
    as_built.usda       commissioning     BMS device IDs and serial-number identities
    bms_overlay.usda    this integration  the CDU's missing BMS device ID
    as_serviced.usda    service           P-101 replaced by a new unit (chapter 12)

    uv run scripts/generate_checkpoints.py
"""
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from passport_layers import passport_files  # noqa: E402

HERE = Path(__file__).resolve().parent.parent
OUT = HERE / "checkpoints"

PRODUCT = "https://id.example-wilo.com/type/2204744"
ASSET = "https://id.example-wilo.com/asset/2204744/{serial}"


def stage_header(prim, doc):
    return f'''#usda 1.0
(
    "{doc}"
    defaultPrim = "{prim}"
    metersPerUnit = 1
    upAxis = "Z"
)
'''


def layer_header(doc):
    return f'''#usda 1.0
(
    "{doc}"
)
'''


PUMP_TYPE = stage_header(
    "StratosGIGA2",
    "Manufacturer layer (stand-in): one pump product type. Box geometry only; the identifier is SYNTHETIC.",
) + f'''
def Xform "StratosGIGA2" (
    kind = "component"
    assetInfo = {{
        dictionary sourceIds = {{
            dictionary wilo_product = {{
                string id = "{PRODUCT}"
                string kind = "type"
            }}
        }}
    }}
)
{{
    def Cube "Body"
    {{
        color3f[] primvars:displayColor = [(0.1, 0.35, 0.6)]
        float3[] extent = [(-0.3, -0.3, -0.3), (0.3, 0.3, 0.3)]
        double size = 0.6
    }}
}}
'''


def pump(name, tag, duty, location, y):
    return f'''                def Xform "{name}" (
                    assetInfo = {{
                        dictionary sourceIds = {{
                            dictionary aif_location = {{
                                string id = "{location}"
                            }}
                            string role = "physical"
                        }}
                    }}
                    customData = {{
                        dictionary aif = {{
                            string dutyRole = "{duty}"
                            string tag = "{tag}"
                        }}
                    }}
                    prepend references = @./pump_type.usda@
                )
                {{
                    double3 xformOp:translate = (0, {y}, 0.6)
                    uniform token[] xformOpOrder = ["xformOp:translate"]
                }}
'''


AS_PLANNED = stage_header(
    "AIF",
    "Plant planner's layer: hall layout, placement and location IDs (SYNTHETIC). No live-data identities.",
) + f'''
def Xform "AIF" (
    kind = "group"
)
{{
    def Xform "Hall1" (
        kind = "group"
    )
    {{
        def Xform "FWS" (
            kind = "group"
        )
        {{
            def Xform "Loop1" (
                kind = "group"
            )
            {{
{pump("P_101", "P-101", "duty", "AIF-01/FWS/L1/P-101", 0)}
{pump("P_102", "P-102", "standby", "AIF-01/FWS/L1/P-102", 1.5)}            }}
        }}

        def Xform "WhiteSpace" (
            kind = "group"
        )
        {{
            def Xform "Pod1" (
                kind = "group"
            )
            {{
                def Xform "Racks"
                {{
                }}

                def Xform "CDU_01" (
                    assetInfo = {{
                        dictionary sourceIds = {{
                            dictionary aif_location = {{
                                string id = "AIF-01/WS/POD1/CDU-01"
                            }}
                        }}
                    }}
                )
                {{
                    double3 xformOp:translate = (40.6, 0, 0)
                    uniform token[] xformOpOrder = ["xformOp:translate"]

                    def Cube "Body"
                    {{
                        color3f[] primvars:displayColor = [(0.5, 0.5, 0.5)]
                        float3[] extent = [(-0.6, -0.6, -0.6), (0.6, 0.6, 0.6)]
                        double size = 1.2
                    }}
                }}
            }}
        }}
    }}

    def Xform "Plant" (
        kind = "group"
    )
    {{
        def Xform "Chiller_01" (
            assetInfo = {{
                dictionary sourceIds = {{
                    dictionary aif_location = {{
                        string id = "AIF-01/CHW/CH-01"
                    }}
                }}
            }}
        )
        {{
            double3 xformOp:translate = (-7.5, 0, 0)
            uniform token[] xformOpOrder = ["xformOp:translate"]
        }}
    }}
}}
'''

SCHEMATICS = layer_header(
    "P&ID drafter's layer: the schematic symbol of P-101. Same location ID as the 3D pump, role = symbol.",
) + '''
over "AIF"
{
    def Xform "Schematics"
    {
        def Xform "FWS_PID"
        {
            def BasisCurves "P_101_sym" (
                assetInfo = {
                    dictionary sourceIds = {
                        dictionary aif_location = {
                            string id = "AIF-01/FWS/L1/P-101"
                        }
                        string role = "symbol"
                    }
                }
            )
            {
                int[] curveVertexCounts = [5]
                point3f[] points = [(0.25, 0, 0), (0, 0.25, 0), (-0.25, 0, 0), (0, -0.25, 0), (0.25, 0, 0)]
                uniform token type = "linear"
                float[] widths = [0.02]
                double3 xformOp:translate = (0, -6, 0.01)
                uniform token[] xformOpOrder = ["xformOp:translate"]
            }
        }
    }
}
'''


def built(name, bms, serial, indent):
    pad = " " * indent
    return f'''{pad}over "{name}" (
{pad}    assetInfo = {{
{pad}        dictionary sourceIds = {{
{pad}            dictionary bms = {{
{pad}                string id = "{bms}"
{pad}            }}
{pad}            dictionary wilo_asset = {{
{pad}                string id = "{ASSET.format(serial=serial)}"
{pad}                string kind = "instance"
{pad}            }}
{pad}        }}
{pad}    }}
{pad})
{pad}{{
{pad}}}
'''


AS_BUILT = layer_header(
    "Commissioning layer: which BMS device and which physical unit (serial) each placement is. SYNTHETIC IDs.",
) + f'''
over "AIF"
{{
    over "Hall1"
    {{
        over "FWS"
        {{
            over "Loop1"
            {{
{built("P_101", "fws-bms:device/2101", "SN-A1001", 16)}
{built("P_102", "fws-bms:device/2102", "SN-A1002", 16)}            }}
        }}
    }}

    over "Schematics"
    {{
        over "FWS_PID"
        {{
{built("P_101_sym", "fws-bms:device/2101", "SN-A1001", 12)}        }}
    }}
}}
'''

# Identical in content to usd/bms_overlay.usda of perfectproducts/two-pump-bindings.
BMS_OVERLAY = layer_header(
    "Two-pump bindings overlay. The hall gives the CDU no BMS device ID, so this layer adds the (SYNTHETIC) ID that the replayed BMS issues for it. Nothing else is authored here.",
) + '''
over "AIF"
{
    over "Hall1"
    {
        over "WhiteSpace"
        {
            over "Pod1"
            {
                over "CDU_01" (
                    assetInfo = {
                        dictionary sourceIds = {
                            dictionary bms = {
                                string id = "fws-bms:device/3001"
                            }
                        }
                    }
                )
                {
                }
            }
        }
    }
}
'''


def serviced(name, indent):
    pad = " " * indent
    return f'''{pad}over "{name}" (
{pad}    assetInfo = {{
{pad}        dictionary sourceIds = {{
{pad}            dictionary wilo_asset = {{
{pad}                string id = "{ASSET.format(serial='SN-A1003')}"
{pad}            }}
{pad}        }}
{pad}    }}
{pad})
{pad}{{
{pad}}}
'''


AS_SERVICED = layer_header(
    "Service record: the unit in slot P-101 was replaced by SN-A1003. Only the physical-unit identity changes.",
) + f'''
over "AIF"
{{
    over "Hall1"
    {{
        over "FWS"
        {{
            over "Loop1"
            {{
{serviced("P_101", 16)}            }}
        }}
    }}

    over "Schematics"
    {{
        over "FWS_PID"
        {{
{serviced("P_101_sym", 12)}        }}
    }}
}}
'''


def root(doc, *layers):
    paths = ",\n".join(f"        @./{layer}@" for layer in layers)
    return f'''#usda 1.0
(
    "{doc}"
    defaultPrim = "AIF"
    metersPerUnit = 1
    upAxis = "Z"
    subLayers = [
{paths}
    ]
)
'''


HALL_DOC = "Hall 1: the composed scene of all owners (strongest first)."
BINDINGS_DOC = "Composable-bindings view: the hall plus the CDU BMS-ID overlay. Values are never stored here."


def checkpoints():
    files, steps = {}, {}
    files["pump_type.usda"] = PUMP_TYPE
    steps[1] = dict(files)
    files["as_planned.usda"] = AS_PLANNED
    files["AIF_Hall1.usda"] = root(HALL_DOC, "as_planned.usda")
    steps[2] = dict(files)
    files["schematics.usda"] = SCHEMATICS
    files["AIF_Hall1.usda"] = root(HALL_DOC, "schematics.usda", "as_planned.usda")
    steps[3] = dict(files)
    files["as_built.usda"] = AS_BUILT
    files["AIF_Hall1.usda"] = root(HALL_DOC, "as_built.usda", "schematics.usda", "as_planned.usda")
    steps[4] = dict(files)
    files["bms_overlay.usda"] = BMS_OVERLAY
    files["two_pump_bindings.usda"] = root(BINDINGS_DOC, "bms_overlay.usda", "AIF_Hall1.usda")
    steps[5] = dict(files)
    for step in range(6, 12):  # chapters 06-11 add contracts and live data, not layers
        steps[step] = dict(files)
    files["as_serviced.usda"] = AS_SERVICED
    files["two_pump_bindings_serviced.usda"] = root(
        BINDINGS_DOC + " As serviced: P-101 replaced.", "bms_overlay.usda", "as_serviced.usda", "AIF_Hall1.usda")
    steps[12] = dict(files)
    files.update(passport_files())  # chapter 13: the digital product passport
    steps[13] = dict(files)
    steps[14] = dict(files)
    return steps


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    steps = checkpoints()
    for step, layers in steps.items():
        folder = OUT / f"{step:02d}"
        folder.mkdir(parents=True)
        for name, text in layers.items():
            (folder / name).parent.mkdir(parents=True, exist_ok=True)
            (folder / name).write_text(text, encoding="utf-8", newline="\n")
    print(f"Wrote {len(steps)} checkpoints to {OUT}")


if __name__ == "__main__":
    main()
