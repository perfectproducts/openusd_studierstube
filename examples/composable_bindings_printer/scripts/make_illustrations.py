"""Generate the chapter illustrations (conceptual SVGs) for the MkDocs pages.

    uv run scripts/make_illustrations.py

Writes docs/examples/composable_bindings_printer/img/NN.svg and architecture.svg
in the repository's docs tree. The figures are conceptual, not USD renders.
"""
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent.parent
OUT = HERE.parent.parent / "docs" / "examples" / "composable_bindings_printer" / "img"

GRAY, RED, BLUE, AMBER = "#94a3b8", "#dc2626", "#2563eb", "#d97706"
INK, PANEL, MUTED_STROKE, NEW_STROKE = "#172b42", "#f0f5fa", "#b8c6d5", "#2563eb"


def printer(x, y, light=GRAY, detail="full", label=None):
    body = {
        "full": '<path d="M8 40 47 57 47 110 8 93Z" fill="#243747" stroke="#dbe4ed"/>'
                '<path d="M15 83 40 94" stroke="#dbe4ed" stroke-width="3"/>',
        "box": "",
        "collision": '<path d="M0 24 55 48 55 124 0 100Z M55 48 110 24 110 100 55 124Z" fill="none" '
                     'stroke="#16a34a" stroke-width="2" stroke-dasharray="5 3"/>',
    }[detail]
    fills = ("#dbe4ed", "#64748b", "#a3b4c5") if detail != "collision" else ("#d9f2e1", "#86c79c", "#b9e3c6")
    text = (f'<text x="{x + 55}" y="{y + 145}" text-anchor="middle" font-size="13">{escape(label)}</text>'
            if label else "")
    return (f'<g transform="translate({x},{y})">'
            f'<path d="M0 24 55 0 110 24 55 48Z" fill="{fills[0]}"/>'
            f'<path d="M0 24 55 48 55 124 0 100Z" fill="{fills[1]}"/>'
            f'<path d="M55 48 110 24 110 100 55 124Z" fill="{fills[2]}"/>{body}'
            f'<circle cx="48" cy="43" r="6" fill="{light}" stroke="white" stroke-width="1.5"/></g>{text}')


def stack(rows):
    """rows: [(text, new?)] drawn bottom-up like a layer stack (strongest on top)."""
    parts = []
    top = 48 + 39 * (4 - len(rows)) if len(rows) <= 4 else 48
    for i, (text, new) in enumerate(rows):
        y = top + 39 * i
        stroke = NEW_STROKE if new else MUTED_STROKE
        weight = 2 if new else 1
        parts.append(f'<rect x="285" y="{y}" width="430" height="31" rx="5" fill="white" '
                     f'stroke="{stroke}" stroke-width="{weight}"/>'
                     f'<text x="300" y="{y + 20}" font-size="14">{escape(text)}</text>')
        if new:
            parts.append(f'<text x="705" y="{y + 20}" font-size="11" text-anchor="end" fill="{NEW_STROKE}">new</text>')
    return "".join(parts)


def frame(title, inner, caption):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 235" role="img" '
            f'aria-label="{escape(title)}: {escape(caption)}">'
            f'<rect width="760" height="235" rx="14" fill="{PANEL}"/>'
            f'<g font-family="Arial,Helvetica,sans-serif" fill="{INK}">'
            f'<text x="24" y="29" font-size="14" font-weight="bold">{escape(title)}</text>{inner}'
            f'<text x="380" y="222" text-anchor="middle" font-size="12" fill="#62748a">{escape(caption)}</text>'
            f'</g></svg>\n')


def arrow():
    return ('<path d="M185 116 H270" stroke="#64748b" stroke-width="2" stroke-dasharray="5 4"/>'
            '<path d="M264 111 270 116 264 121" fill="none" stroke="#64748b"/>')


def standard(number, title, rows, light=GRAY, caption="Printer_01: what is composed on this prim"):
    return frame(f"{number:02d} / {title}", printer(65, 61, light) + arrow() + stack(rows), caption)


IDENT = ("Physical identity SN-2026-001 + geometry", False)
FLEET = ("sourceIds.print_farm.id = PRN-01", False)
ERP = ("sourceIds.erp.id = EQ-4711", False)
MAINT = ("sourceIds.maintenance.id = M-0815", False)

FIGURES = {
    1: standard(1, "Product type", [("Product definition: Geometry + StatusLight", True)],
                caption="printer_type.usda: a type, no individual identity"),
    2: standard(2, "Physical identity", [("Product definition", False), ("assetInfo.serialNumber = SN-2026-001", True)],
                caption="printer_01.usda references the type"),
    3: standard(3, "Factory placement", [("Product definition", False), ("SN-2026-001", False),
                                         ("/World/Factory/Printer_01 at (2, 1, 0) m", True)],
                caption="factory.usda references the physical asset"),
    4: standard(4, "Fleet binding", [IDENT, ("sourceIds.print_farm.id = PRN-01", True)],
                caption="fleet_binding.usda, sublayered by twin.usda"),
    5: standard(5, "ERP binding", [IDENT, FLEET, ("sourceIds.erp.id = EQ-4711", True)],
                caption="erp_binding.usda: dictionaries compose key by key"),
    6: standard(6, "Maintenance binding", [IDENT, FLEET, ERP, ("sourceIds.maintenance.id = M-0815", True)],
                caption="maintenance_binding.usda: no other file edited"),
    7: standard(7, "Layer muting", [IDENT, FLEET, ("erp_binding.usda  (muted)", True), MAINT],
                caption="mute a layer: its opinions disappear, nothing else changes"),
    8: standard(8, "Binding resolver", [IDENT, FLEET, ("index: (print_farm, PRN-01) -> /World/Factory/Printer_01", True)],
                caption="the key is (source system, source ID), never a prim path"),
    9: standard(9, "Session layer", [IDENT, FLEET, ("session: live:chamberTemperature = 65 (simulated)", True)],
                caption="transient state, never saved"),
    10: standard(10, "Fleet adapter", [FLEET, ("native {printer, chamber_temp} -> source, source_id, values", True)],
                 caption="the adapter knows nothing about OpenUSD"),
    11: standard(11, "Measurement contract", [FLEET, ("events.json: printer.chamberTemperature [Cel]", True),
                                              ("bindings.json: print_farm/PRN-01 = Printer 1", True)],
                 caption="the edge accepts only what the contract declares"),
    12: standard(12, "Live event", [FLEET, ("event (print_farm, PRN-01) 54 -> 65 Cel", True),
                                    ("session: live:chamberTemperature", False)],
                 caption="join the event key to composed sourceIds"),
    13: standard(13, "Alarm rule", [FLEET, ("rules.json: chamber > 60 Cel -> alarm gauge", True)],
                 caption="the edge decides alarms once; clients only display them"),
    14: standard(14, "View configuration", [FLEET, ("view.json: 40-60 Cel -> blue..red on StatusLight", True)],
                 light=RED, caption="presentation in a layer under the session layer"),
    15: standard(15, "Nozzle metric", [FLEET, ("chamber temperature", False),
                                       ("fragment: printer.nozzleTemperature, alarm > 250", True)],
                 light=RED, caption="configure --add: additive, no override"),
    16: standard(16, "ERP data", [FLEET, ERP, ("erp event: purchase price 4500 EUR", True)],
                 light=RED, caption="a second system resolves to the same prim"),
    17: frame("17 / Second printer",
              printer(180, 48, RED, label="PRN-01 · 65 °C") + printer(470, 48, BLUE, label="PRN-02 · 42 °C"),
              "one product type, two physical entities"),
    18: frame("18 / Representation variants",
              printer(100, 48, RED, "full", "detailed") + printer(325, 48, RED, "box", "simplified")
              + printer(550, 48, RED, "collision", "simulation"),
              "one entity · SN-2026-001 · PRN-01 · EQ-4711 · three representations"),
}

ARCH = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 520" role="img"
 aria-label="Architecture: source systems feed adapters and the edge; clients join events to the composed OpenUSD stage and write session state">
<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
<path d="M0 0 10 5 0 10z" fill="#475569"/></marker></defs>
<rect width="960" height="520" rx="14" fill="#f0f5fa"/>
<g font-family="Arial,Helvetica,sans-serif" font-size="13" fill="#172b42">
<text x="24" y="30" font-size="15" font-weight="bold">Live half: composable bindings (JSON contracts, events)</text>
<g>
<rect x="24" y="50" width="150" height="34" rx="6" fill="white" stroke="#b8c6d5"/><text x="99" y="72" text-anchor="middle">print_farm (fleet)</text>
<rect x="24" y="92" width="150" height="34" rx="6" fill="white" stroke="#b8c6d5"/><text x="99" y="114" text-anchor="middle">erp</text>
<rect x="24" y="134" width="150" height="34" rx="6" fill="white" stroke="#b8c6d5" stroke-dasharray="4 3"/><text x="99" y="156" text-anchor="middle">maintenance (later)</text>
<rect x="210" y="70" width="120" height="76" rx="6" fill="white" stroke="#64748b"/><text x="270" y="102" text-anchor="middle">adapters</text><text x="270" y="122" text-anchor="middle" font-size="11">map native fields</text>
<rect x="366" y="50" width="200" height="116" rx="6" fill="white" stroke="#2563eb" stroke-width="2"/>
<text x="466" y="74" text-anchor="middle" font-weight="bold">edge service</text>
<text x="466" y="96" text-anchor="middle" font-size="12">composed JSON contract</text>
<text x="466" y="114" text-anchor="middle" font-size="12">events · rules · view · bindings</text>
<text x="466" y="132" text-anchor="middle" font-size="12">validate · alarm · CloudEvents</text>
<text x="466" y="150" text-anchor="middle" font-size="11" fill="#62748a">fragments are additive, not USD arcs</text>
<rect x="602" y="80" width="120" height="56" rx="6" fill="white" stroke="#64748b"/><text x="662" y="104" text-anchor="middle">event bus</text><text x="662" y="122" text-anchor="middle" font-size="11">SSE snapshot + live</text>
<rect x="760" y="44" width="176" height="34" rx="6" fill="white" stroke="#b8c6d5"/><text x="848" y="66" text-anchor="middle">console / dashboard</text>
<rect x="760" y="88" width="176" height="34" rx="6" fill="white" stroke="#b8c6d5"/><text x="848" y="110" text-anchor="middle">capture log</text>
<rect x="760" y="132" width="176" height="44" rx="6" fill="white" stroke="#2563eb" stroke-width="2"/><text x="848" y="152" text-anchor="middle" font-weight="bold">OpenUSD client</text><text x="848" y="168" text-anchor="middle" font-size="11">join key to sourceIds</text>
</g>
<g stroke="#475569" stroke-width="1.6" fill="none" marker-end="url(#a)">
<path d="M174 67 H192 V100 H208"/><path d="M174 109 H208"/><path d="M330 108 H364"/><path d="M566 108 H600"/>
<path d="M722 100 H740 V61 H758"/><path d="M722 105 H758"/><path d="M722 112 H740 V154 H758"/>
</g>
<text x="24" y="232" font-size="15" font-weight="bold">Spatial half: OpenUSD composition</text>
<rect x="24" y="250" width="420" height="250" rx="8" fill="white" stroke="#b8c6d5"/>
<text x="40" y="274" font-weight="bold">twin.usda layer stack (strongest first)</text>
<rect x="40" y="286" width="388" height="28" rx="4" fill="#fff7ed" stroke="#d97706"/><text x="52" y="305">session layer · live:* values, StatusLight color (never saved)</text>
<rect x="40" y="320" width="388" height="26" rx="4" fill="#f8fafc" stroke="#b8c6d5"/><text x="52" y="338">maintenance_binding.usda</text>
<rect x="40" y="350" width="388" height="26" rx="4" fill="#f8fafc" stroke="#b8c6d5"/><text x="52" y="368">erp_binding.usda</text>
<rect x="40" y="380" width="388" height="26" rx="4" fill="#f8fafc" stroke="#b8c6d5"/><text x="52" y="398">fleet_binding.usda</text>
<rect x="40" y="410" width="388" height="26" rx="4" fill="#f8fafc" stroke="#b8c6d5"/><text x="52" y="428">planning_view.usda (variant selection)</text>
<rect x="40" y="440" width="388" height="26" rx="4" fill="#f8fafc" stroke="#64748b"/><text x="52" y="458">factory.usda (placement)</text>
<text x="40" y="488" font-size="11" fill="#62748a">solid boxes = sublayers of one layer stack</text>
<g stroke="#475569" stroke-width="1.6" fill="none" stroke-dasharray="6 4" marker-end="url(#a)">
<path d="M640 330 V354"/>
</g>
<rect x="502" y="440" width="260" height="30" rx="6" fill="white" stroke="#64748b"/><text x="632" y="460" text-anchor="middle">/World/Factory/Printer_01</text>
<rect x="520" y="296" width="240" height="32" rx="6" fill="white" stroke="#64748b"/><text x="640" y="317" text-anchor="middle">printer_01.usda · serial</text>
<rect x="520" y="356" width="240" height="42" rx="6" fill="white" stroke="#64748b"/><text x="640" y="374" text-anchor="middle">printer_type.usda</text><text x="640" y="391" text-anchor="middle" font-size="11">Geometry · StatusLight</text>
<rect x="790" y="356" width="150" height="42" rx="6" fill="white" stroke="#64748b"/><text x="865" y="374" text-anchor="middle">{representation}</text><text x="865" y="391" text-anchor="middle" font-size="11">detailed · simplified · sim</text>
<g stroke="#475569" stroke-width="1.6" fill="none" marker-end="url(#a)"><path d="M760 377 H788"/><path d="M428 453 H500"/></g>
<path d="M632 440 V418 H500 V312 H518" stroke="#475569" stroke-width="1.6" fill="none" stroke-dasharray="6 4" marker-end="url(#a)"/>
<text x="508" y="285" font-size="11" fill="#62748a">dashed = references · solid = defines / selects variant</text>
<path d="M848 176 V230 H234 V284" stroke="#d97706" stroke-width="2" fill="none" marker-end="url(#a)"/>
<text x="560" y="224" font-size="12" fill="#b45309">client writes transient state into the session layer</text>
</g></svg>
'''


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for number, svg in FIGURES.items():
        (OUT / f"{number:02d}.svg").write_text(svg, newline="\n", encoding="utf-8")
    (OUT / "architecture.svg").write_text(ARCH, newline="\n", encoding="utf-8")
    print(f"wrote {len(FIGURES) + 1} SVGs to {OUT}")


if __name__ == "__main__":
    main()
