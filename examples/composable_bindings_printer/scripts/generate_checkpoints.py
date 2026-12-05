"""Write the cumulative OpenUSD checkpoints checkpoints/01 ... checkpoints/18.

Every checkpoint folder is complete on its own: it contains every layer the
tutorial has written up to that chapter. Shared geometry lives once in
../../assets/. This script is the single source of truth; the tutorial pages
include the generated files verbatim.

    uv run scripts/generate_checkpoints.py
"""
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
OUT = HERE / "checkpoints"

HEADER = '''#usda 1.0
(
    defaultPrim = "{prim}"
    metersPerUnit = 1
    upAxis = "Z"
)
'''

STATUS_LIGHT = '''    def Sphere "StatusLight"
    {
        double radius = 0.05
        float3[] extent = [(-0.05, -0.05, -0.05), (0.05, 0.05, 0.05)]
        color3f[] primvars:displayColor = [(0.5, 0.5, 0.5)]
        double3 xformOp:translate = (0.42, -0.42, 1.72)
        uniform token[] xformOpOrder = ["xformOp:translate"]
    }
'''

PRINTER_TYPE = HEADER.format(prim="Printer") + '''
def Xform "Printer" (
    kind = "component"
)
{
    def Xform "Geometry" (
        prepend references = @../../assets/printer_detailed.usda@
    )
    {
    }

''' + STATUS_LIGHT + '''}
'''

PRINTER_TYPE_VARIANTS = HEADER.format(prim="Printer") + '''
def Xform "Printer" (
    kind = "component"
    prepend variantSets = "representation"
    variants = {
        string representation = "detailed"
    }
)
{
''' + STATUS_LIGHT + '''    variantSet "representation" = {
        "detailed" {
            def Xform "Geometry" (
                prepend references = @../../assets/printer_detailed.usda@
            )
            {
            }

        }
        "simplified" {
            def Xform "Geometry" (
                prepend references = @../../assets/printer_simplified.usda@
            )
            {
            }

        }
        "simulation" {
            def Xform "Geometry" (
                prepend references = @../../assets/printer_simulation.usda@
            )
            {
            }

        }
    }
}
'''


def physical_printer(serial):
    return HEADER.format(prim="Printer") + f'''
def Xform "Printer" (
    assetInfo = {{
        string serialNumber = "{serial}"
    }}
    prepend references = @./printer_type.usda@
)
{{
}}
'''


# Printer stations in the shop-floor scene (assets/shopfloor/): against the back
# wall, under the extraction ducts. The asset's door faces +x, so -90 deg about z
# turns it towards the aisle (-y).
STATION_1 = (-1.45, 2.4)
STATION_2 = (0.55, 2.4)


def placed(name, asset, x, y):
    return f'''        def Xform "{name}" (
            prepend references = @./{asset}@
        )
        {{
            double3 xformOp:translate = ({x}, {y}, 0)
            float xformOp:rotateZ = -90
            uniform token[] xformOpOrder = ["xformOp:translate", "xformOp:rotateZ"]
        }}
'''


ENVIRONMENT = '''        # The room: a payload, so a stage can be opened without it.
        def Xform "Environment" (
            prepend payload = @../../assets/shopfloor/Shopfloor_environment.usda@
        )
        {
        }
'''


def shopfloor(*printers):
    body = "\n".join([ENVIRONMENT] + [placed(*p) for p in printers])
    return HEADER.format(prim="World") + f'''
def Xform "World" (
    kind = "assembly"
)
{{
    def Xform "Shopfloor" (
        kind = "group"
    )
    {{
{body}    }}
}}
'''


def binding_layer(owner, system, entries):
    """entries: [(prim name, source-issued id), ...]"""
    overs = "\n".join(f'''        over "{name}" (
            assetInfo = {{
                dictionary sourceIds = {{
                    dictionary {system} = {{
                        string id = "{source_id}"
                    }}
                }}
            }}
        )
        {{
        }}
''' for name, source_id in entries)
    return f'''#usda 1.0
(
    doc = "Source identities issued by {owner}. Owned by that integration; no geometry, no placement."
)

over "World"
{{
    over "Shopfloor"
    {{
{overs}    }}
}}
'''


def twin(*layers):
    paths = ", ".join(f"@./{layer}@" for layer in layers)
    return f'''#usda 1.0
(
    defaultPrim = "World"
    metersPerUnit = 1
    upAxis = "Z"
    subLayers = [{paths}]
)
'''


PLANNING_VIEW = '''#usda 1.0
(
    doc = "Planning application: show printers in their simplified (procedural) form. Selection only; no geometry."
)

over "World"
{
    over "Shopfloor"
    {
        over "Printer_01" (
            variants = {
                string representation = "simplified"
            }
        )
        {
        }

        over "Printer_02" (
            variants = {
                string representation = "simplified"
            }
        )
        {
        }
    }
}
'''

CONFLICT = binding_layer("a misconfigured integration (conflict experiment)", "print_farm",
                         [("Printer_01", "PRN-99")])
TWIN_CONFLICT = '''#usda 1.0
(
    defaultPrim = "World"
    metersPerUnit = 1
    upAxis = "Z"
    subLayers = [@./conflict_experiment.usda@, @./twin.usda@]
    doc = "Optional experiment from chapter 07: a stronger layer re-issues the print_farm ID."
)
'''

# Optional refactor in chapter 18: bindings that travel with the asset.
LOCAL_BINDINGS = '''#usda 1.0
(
    doc = "Asset-local source identities of printer SN-2026-001, authored at /Printer."
)

over "Printer" (
    assetInfo = {
        dictionary sourceIds = {
            dictionary erp = {
                string id = "EQ-4711"
            }
            dictionary print_farm = {
                string id = "PRN-01"
            }
        }
    }
)
{
}
'''

LOCAL_PRINTER = '''#usda 1.0
(
    defaultPrim = "Printer"
    metersPerUnit = 1
    upAxis = "Z"
    subLayers = [@./printer_01_bindings.usda@]
)

def Xform "Printer" (
    assetInfo = {
        string serialNumber = "SN-2026-001"
    }
    prepend references = @../printer_type.usda@
)
{
}
'''

LOCAL_LAB = HEADER.format(prim="World") + '''
def Xform "World" (
    kind = "assembly"
)
{
    def Xform "Lab" (
        kind = "group"
    )
    {
        def Xform "Printer_01" (
            prepend references = @./printer_01_local.usda@
        )
        {
            double3 xformOp:translate = (-3, 2, 0)
            uniform token[] xformOpOrder = ["xformOp:translate"]
        }
    }
}
'''


def checkpoints():
    files = {}
    steps = {}

    files["printer_type.usda"] = PRINTER_TYPE
    steps[1] = dict(files)

    files["printer_01.usda"] = physical_printer("SN-2026-001")
    steps[2] = dict(files)

    files["shopfloor.usda"] = shopfloor(("Printer_01", "printer_01.usda", *STATION_1))
    steps[3] = dict(files)

    files["fleet_binding.usda"] = binding_layer("the print-farm fleet manager", "print_farm",
                                                [("Printer_01", "PRN-01")])
    files["twin.usda"] = twin("fleet_binding.usda", "shopfloor.usda")
    steps[4] = dict(files)

    files["erp_binding.usda"] = binding_layer("the ERP system", "erp", [("Printer_01", "EQ-4711")])
    files["twin.usda"] = twin("erp_binding.usda", "fleet_binding.usda", "shopfloor.usda")
    steps[5] = dict(files)

    files["maintenance_binding.usda"] = binding_layer("the maintenance system", "maintenance",
                                                      [("Printer_01", "M-0815")])
    files["twin.usda"] = twin("maintenance_binding.usda", "erp_binding.usda", "fleet_binding.usda",
                              "shopfloor.usda")
    steps[6] = dict(files)

    steps[7] = dict(files, **{"conflict_experiment.usda": CONFLICT, "twin_conflict.usda": TWIN_CONFLICT})
    # Chapters 08-16 add scripts and JSON contracts; the OpenUSD layers stay as in 06.
    for step in range(8, 17):
        steps[step] = dict(files)

    files["printer_02.usda"] = physical_printer("SN-2026-002")
    files["shopfloor.usda"] = shopfloor(("Printer_01", "printer_01.usda", *STATION_1),
                                    ("Printer_02", "printer_02.usda", *STATION_2))
    files["fleet_binding.usda"] = binding_layer("the print-farm fleet manager", "print_farm",
                                                [("Printer_01", "PRN-01"), ("Printer_02", "PRN-02")])
    files["erp_binding.usda"] = binding_layer("the ERP system", "erp",
                                              [("Printer_01", "EQ-4711"), ("Printer_02", "EQ-4712")])
    steps[17] = dict(files)

    files["printer_type.usda"] = PRINTER_TYPE_VARIANTS
    files["planning_view.usda"] = PLANNING_VIEW
    files["twin.usda"] = twin("maintenance_binding.usda", "erp_binding.usda", "fleet_binding.usda",
                              "planning_view.usda", "shopfloor.usda")
    files["asset_local/printer_01_bindings.usda"] = LOCAL_BINDINGS
    files["asset_local/printer_01_local.usda"] = LOCAL_PRINTER
    files["asset_local/lab.usda"] = LOCAL_LAB
    steps[18] = dict(files)
    return steps


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    for step, layers in checkpoints().items():
        folder = OUT / f"{step:02d}"
        for name, text in layers.items():
            path = folder / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, newline="\n", encoding="utf-8")
    print(f"Wrote {len(checkpoints())} checkpoints to {OUT}")


if __name__ == "__main__":
    main()
