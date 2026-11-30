"""The chapter 13 passport: IDTA submodel templates as OpenUSD layers (used by generate_checkpoints.py).

Follows the AAS-to-OpenUSD mapping of the "One Pump, One Passport" project (SyncTwin):

* one TEMPLATE layer per IDTA submodel template: `over` prims that carry the semantics
  (semantic IDs, model types, value types, units) and declare attributes, but hold no values;
* one TYPE layer for the product type (AAS kind Type);
* one layer per SERIAL (AAS kind Instance). Its root prim `specializes` a class prim that
  references the type layer: AAS `derivedFrom` becomes USD's weakest arc, so the serial's own
  values win and everything else is inherited, recognisably as inherited;
* every submodel, collection and list item `specializes` a local `over` prim that references
  its template prim, so each field gets its meaning from the template layer;
* list items without names are `t0, t1 …` in the type and `s0, s1 …` in a serial, so a
  serial's items add to the type's instead of replacing them by position.

Semantic IDs are the IDTA identifiers as used by that project, for the subset this tutorial
needs. Check them against the published templates before any non-demo use. Every VALUE in
these layers is synthetic.
"""

PRODUCT = "https://id.example-wilo.com/type/2204744"
ASSET = "https://id.example-wilo.com/asset/2204744/{}"
REPO = "https://github.com/perfectproducts/two-pump-bindings/raw/a701d9317cf40a503757d74263d9a1e8eb2946c8"

# template file -> (template label, {prim: (modelType, semanticId, [(attribute, usd type, aas meta)])})
TEMPLATES = {
    "IDTA_02006-3-0_Nameplate.usda": ("IDTA 02006-3-0 Digital Nameplate for Industrial Equipment", {
        "Nameplate": ("Submodel", "https://admin-shell.io/idta/nameplate/3/0/Nameplate", [
            ("ManufacturerName:en", "string", {"modelType": "MultiLanguageProperty", "semanticId": "0112/2///61987#ABA565#009", "language": "en"}),
            ("ManufacturerProductDesignation:en", "string", {"modelType": "MultiLanguageProperty", "semanticId": "0112/2///61987#ABA567#009", "language": "en"}),
            ("ProductArticleNumberOfManufacturer", "string", {"modelType": "Property", "semanticId": "0112/2///61987#ABA581#007", "valueType": "xs:string"}),
            ("SerialNumber", "string", {"modelType": "Property", "semanticId": "0112/2///61987#ABA951#009", "valueType": "xs:string"}),
            ("DateOfManufacture", "string", {"modelType": "Property", "semanticId": "0112/2///61987#ABB757#007", "valueType": "xs:date"}),
            ("YearOfConstruction", "string", {"modelType": "Property", "semanticId": "0112/2///61987#ABP000#002", "valueType": "xs:string"}),
        ]),
        "Markings": ("SubmodelElementList", "0112/2///61360_7#AAS006#001", []),
        "Marking": ("SubmodelElementCollection", "0112/2///61360_7#AAS009#001", [
            ("MarkingName", "string", {"modelType": "Property", "semanticId": "0112/2///61987#ABA231#009", "valueType": "xs:string"}),
            ("MarkingAdditionalText", "string", {"modelType": "Property", "semanticId": "0112/2///61987#ABB146#007", "valueType": "xs:string"}),
        ]),
    }),
    "IDTA_02023-1-0_CarbonFootprint.usda": ("IDTA 02023-1-0 Carbon Footprint", {
        "CarbonFootprint": ("Submodel", "https://admin-shell.io/idta/CarbonFootprint/CarbonFootprint/1/0", []),
        "ProductCarbonFootprints": ("SubmodelElementList", "https://admin-shell.io/idta/CarbonFootprint/ProductCarbonFootprints/1/0", []),
        "ProductCarbonFootprint": ("SubmodelElementCollection", "https://admin-shell.io/idta/CarbonFootprint/ProductCarbonFootprint/1/0", [
            ("PcfCO2eq", "double", {"modelType": "Property", "semanticId": "0173-1#02-ABG855#003", "valueType": "xs:decimal", "unit": "kg CO2e"}),
            ("PcfCalculationMethods", "string[]", {"modelType": "SubmodelElementList", "semanticId": "https://admin-shell.io/idta/CarbonFootprint/PcfCalculationMethods/1/0"}),
            ("LifeCyclePhases", "string[]", {"modelType": "SubmodelElementList", "semanticId": "https://admin-shell.io/idta/CarbonFootprint/LifeCyclePhases/1/0"}),
        ]),
    }),
    "IDTA_02005-1-1_SimulationModels.usda": ("IDTA 02005-1-1 Provision of Simulation Models", {
        "SimulationModels": ("Submodel", "https://admin-shell.io/idta/SubmodelTemplate/SimulationModels/1/1", []),
        "SimulationModel": ("SubmodelElementCollection", "https://admin-shell.io/idta/SimulationModels/SimulationModel/1/1", [
            ("TypeOfModel", "string", {"modelType": "Property", "semanticId": "https://admin-shell.io/idta/SimulationModels/TypeOfModel/1/0", "valueType": "xs:string"}),
            ("ScopeOfModel", "string", {"modelType": "Property", "semanticId": "https://admin-shell.io/idta/SimulationModels/ScopeOfModel/1/0", "valueType": "xs:string"}),
            ("ParamMethod", "string", {"modelType": "Property", "semanticId": "https://admin-shell.io/idta/SimulationModels/ParamMethod/1/0", "valueType": "xs:string"}),
            ("ParamFile", "asset", {"modelType": "File", "semanticId": "https://admin-shell.io/idta/SimulationModels/ParamFile/1/0"}),
        ]),
        "ModelFile": ("SubmodelElementCollection", "https://admin-shell.io/idta/SimulationModels/ModelFile/1/0", [
            ("ModelFileType", "string", {"modelType": "Property", "semanticId": "https://admin-shell.io/idta/SimulationModels/ModelFileType/1/0", "valueType": "xs:string"}),
        ]),
        "ModelFileVersion": ("SubmodelElementCollection", "https://admin-shell.io/idta/SimulationModels/ModelFileVersion/1/0", [
            ("ModelVersionId", "string", {"modelType": "Property", "semanticId": "https://admin-shell.io/idta/SimulationModels/ModelVersionId/1/0", "valueType": "xs:string"}),
            ("DigitalFile", "asset", {"modelType": "File", "semanticId": "https://admin-shell.io/idta/SimulationModels/DigitalFile/1/0"}),
        ]),
    }),
}
PREFIX = {"IDTA_02006-3-0_Nameplate.usda": "_IDTA_02006_", "IDTA_02023-1-0_CarbonFootprint.usda": "_IDTA_02023_",
          "IDTA_02005-1-1_SimulationModels.usda": "_IDTA_02005_"}


def _dict(values, indent):
    pad = " " * indent
    lines = [f"{pad}dictionary aas = {{"]
    for key, value in sorted(values.items()):
        lines.append(f'{pad}    string {key} = "{value}"')
    return "\n".join(lines + [f"{pad}}}"])


def template_layer(file):
    label, prims = TEMPLATES[file]
    out = [f'#usda 1.0\n(\n    "{label}: submodel template as an OpenUSD layer. Semantics only: '
           f'declared attributes, no values. Passport prims specialize these prims (via local over prims)."\n)\n']
    for prim, (model, sem, attrs) in prims.items():
        meta = {"modelType": model, "semanticId": sem}
        if model == "Submodel":
            meta["template"] = label
        out.append(f'over "{prim}" (\n    customData = {{\n{_dict(meta, 8)}\n    }}\n)\n{{')
        for name, usd_type, aas in attrs:
            out.append(f'    custom {usd_type} aas:{name} (\n        customData = {{\n{_dict(aas, 12)}\n        }}\n    )')
        out.append("}\n")
    return "\n".join(out)


def bindings_block(rel):
    """The local `over` prims through which a passport layer reaches every template prim."""
    out = []
    for file, (label, prims) in TEMPLATES.items():
        for prim in prims:
            out.append(f'over "{PREFIX[file]}{prim}" (\n    prepend references = @{rel}templates/{file}@</{prim}>\n)\n{{\n}}\n')
    return "\n".join(out)


def _shell(kind, name, aas_id, asset_id, extra=""):
    ids = "wilo_product" if kind == "Type" else "wilo_asset"
    k = "type" if kind == "Type" else "instance"
    return f'''def Scope "{name}" (
    assetInfo = {{
        dictionary sourceIds = {{
            dictionary {ids} = {{
                string id = "{asset_id}"
                string kind = "{k}"
            }}
        }}
    }}
    customData = {{
        dictionary aas = {{
            string assetKind = "{kind}"{extra}
            string globalAssetId = "{asset_id}"
            string id = "{aas_id}"
            string modelType = "AssetAdministrationShell"
        }}
    }}'''


TYPE_LAYER = f'''#usda 1.0
(
    "SYNTHETIC passport of the product TYPE (AAS kind Type): values common to every unit. Meaning comes from ../templates/."
    defaultPrim = "StratosGIGA2_2204744"
)

{_shell("Type", "StratosGIGA2_2204744", "https://id.example-wilo.com/aas/type/2204744", PRODUCT)}
)
{{
    def Scope "Nameplate" (
        prepend specializes = </_IDTA_02006_Nameplate>
    )
    {{
        custom string aas:ManufacturerName:en = "Example pump manufacturer (synthetic)"
        custom string aas:ManufacturerProductDesignation:en = "In-line circulator 65/1-37 (synthetic)"
        custom string aas:ProductArticleNumberOfManufacturer = "2204744"

        def Scope "Markings" (
            prepend specializes = </_IDTA_02006_Markings>
        )
        {{
            def Scope "t0" (
                prepend specializes = </_IDTA_02006_Marking>
            )
            {{
                custom string aas:MarkingName = "CE"
            }}
        }}
    }}

    def Scope "CarbonFootprint" (
        prepend specializes = </_IDTA_02023_CarbonFootprint>
    )
    {{
        def Scope "ProductCarbonFootprints" (
            prepend specializes = </_IDTA_02023_ProductCarbonFootprints>
        )
        {{
            def Scope "t0" (
                prepend specializes = </_IDTA_02023_ProductCarbonFootprint>
            )
            {{
                custom string[] aas:LifeCyclePhases = ["A1-A3"]
                custom string[] aas:PcfCalculationMethods = ["GHG Protocol"]
                custom double aas:PcfCO2eq = 312
            }}
        }}
    }}

    def Scope "SimulationModels" (
        prepend specializes = </_IDTA_02005_SimulationModels>
    )
    {{
        def Scope "SimulationModel01" (
            prepend specializes = </_IDTA_02005_SimulationModel>
        )
        {{
            custom string aas:ParamMethod = "by setting file"
            custom string aas:ScopeOfModel = "Dynamics"
            custom string aas:TypeOfModel = "Lumped element model"

            def Scope "ModelFile" (
                prepend specializes = </_IDTA_02005_ModelFile>
            )
            {{
                custom string aas:ModelFileType = "FMI 2.0 co-simulation"

                def Scope "ModelFileVersion01" (
                    prepend specializes = </_IDTA_02005_ModelFileVersion>
                )
                {{
                    custom asset aas:DigitalFile = @{REPO}/sim/fmus/FWS_StratosGIGA2Pump.fmu@
                    custom string aas:ModelVersionId = "1.0"
                }}
            }}
        }}
    }}
}}

{bindings_block("../")}'''


def instance_layer(serial, date, pcf=None):
    name = serial.replace("-", "_")
    footprint = "" if pcf is None else f'''
    def Scope "CarbonFootprint" (
        prepend specializes = </_IDTA_02023_CarbonFootprint>
    )
    {{
        def Scope "ProductCarbonFootprints" (
            prepend specializes = </_IDTA_02023_ProductCarbonFootprints>
        )
        {{
            def Scope "s0" (
                prepend specializes = </_IDTA_02023_ProductCarbonFootprint>
            )
            {{
                custom string[] aas:LifeCyclePhases = ["A1-A3"]
                custom string[] aas:PcfCalculationMethods = ["GHG Protocol"]
                custom double aas:PcfCO2eq = {pcf}
            }}
        }}
    }}
'''
    extra = '\n            string derivedFrom = "https://id.example-wilo.com/aas/type/2204744"'
    return f'''#usda 1.0
(
    "SYNTHETIC passport of unit {serial} (AAS kind Instance): only what differs from the type. derivedFrom = specializes </_StratosGIGA2_2204744>."
    defaultPrim = "{name}"
)

{_shell("Instance", name, ASSET.format(serial).replace("/asset/", "/aas/asset/"), ASSET.format(serial), extra)}
    prepend specializes = </_StratosGIGA2_2204744>
)
{{
    def Scope "Nameplate" (
        prepend specializes = </_IDTA_02006_Nameplate>
    )
    {{
        custom string aas:DateOfManufacture = "{date}"
        custom string aas:SerialNumber = "{serial}"
        custom string aas:YearOfConstruction = "{date[:4]}"

        def Scope "Markings" (
            prepend specializes = </_IDTA_02006_Markings>
        )
        {{
            def Scope "s0" (
                prepend specializes = </_IDTA_02006_Marking>
            )
            {{
                custom string aas:MarkingAdditionalText = "{ASSET.format(serial)}"
                custom string aas:MarkingName = "IEC 61406 identification link"
            }}
        }}
    }}
{footprint}
    def Scope "SimulationModels" (
        prepend specializes = </_IDTA_02005_SimulationModels>
    )
    {{
        def Scope "SimulationModel01" (
            prepend specializes = </_IDTA_02005_SimulationModel>
        )
        {{
            custom asset aas:ParamFile = @{REPO}/sim/params/{serial}.ssv@
        }}
    }}
}}

class "_StratosGIGA2_2204744" (
    prepend references = @../type/StratosGIGA2_2204744_type.usda@</StratosGIGA2_2204744>
)
{{
}}

{bindings_block("../")}'''


def passport_files():
    files = {f"passport/templates/{name}": template_layer(name) for name in TEMPLATES}
    files["passport/type/StratosGIGA2_2204744_type.usda"] = TYPE_LAYER
    files["passport/instances/StratosGIGA2_2204744_SN-A1001.usda"] = instance_layer("SN-A1001", "2027-05-18", pcf=309)
    files["passport/instances/StratosGIGA2_2204744_SN-A1002.usda"] = instance_layer("SN-A1002", "2027-05-19")
    return files
