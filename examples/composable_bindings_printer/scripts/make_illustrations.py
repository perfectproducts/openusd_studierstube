"""Generate the chapter illustrations (conceptual SVGs) for the MkDocs pages.

    uv run scripts/make_illustrations.py

Writes docs/examples/composable_bindings_printer/img/NN.svg, architecture.svg and workflow.svg
in the repository's docs tree. The figures are conceptual, not USD renders. Chapters 01-09
and 18 show the layer stack (strongest on top, one color per owner) and the composed
result on Printer_01; chapters 10-17 show the event flow, from a source system's native
record through the adapter and the edge service to the public event and the OpenUSD client.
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


# One color per owner, used for its layer plate and for what it contributes.
OWNER = {
    "session": ("#dc2626", "session layer", "live state, never saved"),
    "maintenance": ("#9333ea", "maintenance_binding.usda", "maintenance identity"),
    "erp": ("#16a34a", "erp_binding.usda", "ERP identity"),
    "fleet": ("#2563eb", "fleet_binding.usda", "fleet identity"),
    "planning": ("#d97706", "planning_view.usda", "variant selection"),
    "shopfloor": ("#64748b", "shopfloor.usda", "spatial context"),
    "printer_01": ("#0891b2", "printer_01.usda", "physical identity · SN-2026-001"),
    "printer_02": ("#0891b2", "printer_02.usda", "physical identity · SN-2026-002"),
    "type": ("#475569", "printer_type.usda", "reusable product definition"),
    "variants": ("#a16207", "{representation}", "detailed · simplified · simulation"),
}
SUBLAYERS = ["session", "maintenance", "erp", "fleet", "planning", "shopfloor"]
PW, SKEW, PH, STEP = 250, 46, 30, 38      # plate width, skew, height, vertical step


def badge(x, y, color):
    return (f'<rect x="{x}" y="{y - 9}" width="34" height="16" rx="8" fill="{color}"/>'
            f'<text x="{x + 17}" y="{y + 3}" font-size="10" font-weight="bold" text-anchor="middle" '
            f'fill="white">NEW</text>')


def plate(x, y, owner, state, width=PW, skew=SKEW, short=False):
    color, name, sub = OWNER[owner]
    new, muted = state == "new", state == "muted"
    dash = ' stroke-dasharray="5 4"' if owner == "session" or muted else ""
    stroke = "#94a3b8" if muted else color
    fill = "#e2e8f0" if muted else color
    label = name + (" (muted)" if muted else "")
    sub = sub.split(" · ")[-1] if short else sub
    cx = x + (width + skew) / 2
    name_fill = ' fill="#94a3b8"' if muted else ""
    out = (f'<path d="M{x} {y + PH} L{x + width} {y + PH} L{x + width + skew} {y} L{x + skew} {y} Z" '
           f'fill="{fill}" fill-opacity="{".28" if new else ".10"}" stroke="{stroke}" '
           f'stroke-width="{2.4 if new else 1.2}"{dash}/>'
           f'<text x="{cx}" y="{y + 13}" font-size="12" font-weight="bold" text-anchor="middle"{name_fill}>'
           f'{escape(label)}</text>'
           f'<text x="{cx}" y="{y + 25}" font-size="10" text-anchor="middle" fill="{stroke}">{escape(sub)}</text>')
    if new:
        out += badge(x + width + skew - 8, y, color)
    return out


def ref_arrow(x, y, label):
    return (f'<path d="M{x} {y} V{y + 18}" stroke="#475569" stroke-width="1.4" stroke-dasharray="4 3"/>'
            f'<path d="M{x - 4} {y + 13} L{x} {y + 18} L{x + 4} {y + 13}" fill="none" stroke="#475569"/>'
            f'<text x="{x + 8}" y="{y + 13}" font-size="10" fill="#62748a">{label}</text>')


def layer_stack(layers, x=24, y=58):
    """layers: {owner: 'old' | 'new' | 'muted'}. Sublayers on top, then the reference chain."""
    parts, cy = [], y
    subs = [o for o in SUBLAYERS if o in layers]
    for owner in subs:
        parts.append(plate(x, cy, owner, layers[owner]))
        cy += STEP
    if any(o in layers for o in ("fleet", "erp", "maintenance")):
        top = y + (STEP if "session" in layers else 0)
        bottom = cy - STEP + PH
        bx = x + PW + SKEW + 30
        parts.append(f'<path d="M{bx} {top} h8 V{bottom} h-8" fill="none" stroke="#94a3b8"/>'
                     f'<text x="{bx + 20}" y="{(top + bottom) / 2}" font-size="10" fill="#62748a" '
                     f'text-anchor="middle" transform="rotate(-90 {bx + 20} {(top + bottom) / 2})">'
                     f'twin.usda sublayers</text>')
    for owner in ("printer_01", "type", "variants"):
        if owner not in layers:
            continue
        if cy > y:
            parts.append(ref_arrow(x + (PW + SKEW) / 2, cy - 5, "variant set" if owner == "variants" else "reference"))
            cy += 18
        if owner == "printer_01" and "printer_02" in layers:
            half = (PW - SKEW / 2 - 8) / 2
            parts.append(plate(x, cy, "printer_01", layers["printer_01"], half, SKEW / 2, True))
            parts.append(plate(x + half + SKEW / 2 + 8, cy, "printer_02", layers["printer_02"], half, SKEW / 2, True))
        else:
            parts.append(plate(x, cy, owner, layers[owner]))
        cy += STEP
    return "".join(parts), cy


def card(x, y, w, lines, light, title="Printer_01"):
    """The composed result on Printer_01: an icon and one line per contribution (text, owner, new?)."""
    h = max(150, 92 + 19 * max(0, len(lines) - 3))
    out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="white" stroke="#cbd5e1"/>',
           f'<g transform="translate({x + 10},{y + 10}) scale(0.6)">{printer(0, 0, light)}</g>',
           f'<text x="{x + 90}" y="{y + 22}" font-size="13" font-weight="bold">{escape(title)}</text>',
           f'<text x="{x + 90}" y="{y + 36}" font-size="10" fill="#62748a">composed result</text>']
    for i, (text, owner, new) in enumerate(lines):
        color = OWNER[owner][0] if owner else INK
        xx, yy = (x + 90, y + 56 + 18 * i) if i < 3 else (x + 12, y + 104 + 19 * (i - 3))
        weight = ' font-weight="bold"' if new else ""
        out.append(f'<text x="{xx}" y="{yy}" font-size="11" fill="{color}"{weight}>{escape(text)}</text>')
    return "".join(out), y + h


def contract(x, y, items):
    """The edge's integration contract: additive JSON fragments (text, new?)."""
    out = [f'<text x="{x}" y="{y - 8}" font-size="11" font-weight="bold" fill="#62748a">'
           f'edge service contract (JSON)</text>']
    for i, (text, new) in enumerate(items):
        yy = y + i * 25
        weight = ' font-weight="bold"' if new else ""
        out.append(f'<rect x="{x}" y="{yy}" width="206" height="20" rx="4" fill="{"#eff6ff" if new else "white"}" '
                   f'stroke="{NEW_STROKE if new else MUTED_STROKE}" stroke-width="{2 if new else 1}"/>'
                   f'<text x="{x + 8}" y="{yy + 14}" font-size="11"{weight}>{escape(text)}</text>')
    return "".join(out), y + 25 * len(items)


def figure(number, title, layers, lines, items, light, caption):
    stack_svg, bottom = layer_stack(layers)
    card_w = 250 if items is None else 232
    card_svg, card_bottom = card(384, 58, card_w, lines, light, "/Printer (type)" if number == 1 else "Printer_01")
    contract_svg, contract_bottom = contract(624, 76, items) if items else ("", 0)
    height = max(bottom, card_bottom, contract_bottom) + 40
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 860 {height}" role="img" '
            f'aria-label="{number:02d} {escape(title)}: {escape(caption)}">'
            f'<rect width="860" height="{height}" rx="14" fill="{PANEL}"/>'
            f'<g font-family="Arial,Helvetica,sans-serif" fill="{INK}">'
            f'<text x="24" y="30" font-size="15" font-weight="bold">{number:02d} / {escape(title)}</text>'
            f'<text x="24" y="46" font-size="10" fill="#62748a">OpenUSD layer stack · strongest on top</text>'
            f'{stack_svg}{card_svg}{contract_svg}'
            f'<text x="430" y="{height - 14}" text-anchor="middle" font-size="12" fill="#62748a">'
            f'{escape(caption)}</text></g></svg>\n')


# ---- Part 2 and 3 (chapters 10-17): the event flow, from the source's record to the printer ----
# Each column is a list of lines (text, style, new?); style: head, code, text, reject or session.
FLOW_COLUMNS = [  # (x, width, title, subtitle, first chapter it is active)
    (20, 156, "source systems", "native records", 10),
    (200, 128, "adapter", "maps native fields", 10),
    (352, 206, "edge service", "contract · rules · one format", 11),
    (582, 170, "public event", "CloudEvent · OTLP gauges", 11),
    (776, 186, "OpenUSD client", "key -> prim · session layer", 12),
]
MONO = "Consolas,Menlo,monospace"


def flow_lines(n):
    """What each column holds after chapter n, cumulatively; the lines new in chapter n are marked."""
    spool = ("spool: PLA, 220 g", "spool: PETG-CF, 1000 g")[n >= 16]
    source = [("fleet manager (print_farm)", "head", False),
              ('printer: "PRN-01"', "code", n == 10), ("chamber_temp: 65", "code", n == 10)]
    if n == 11:
        source.append(('printer: "PRN-07"', "code", True))
    if n >= 15:
        source += [(f"nozzle_temp: {240 if n >= 16 else 255}", "code", n in (15, 16)), (spool, "code", n in (15, 16))]
    if n >= 17:
        source.append(('printer: "PRN-02" · 42', "code", n == 17))
    if n >= 16:
        source += [("ERP", "head", n == 16), ('equipment_no: "EQ-4711"', "code", n == 16),
                   ("next_order: SO-2041,", "code", n == 16), ("  PETG-CF, 380 g", "code", n == 16)]
    if n >= 17:
        source.append(('"EQ-4712": SO-2042', "code", True))

    adapter = [("print_farm.json", "text", n == 10), ("fields -> metrics", "text", n == 10),
               ("IDs copied verbatim", "text", n == 10)]
    if n >= 15:
        adapter.append(("+ print_farm_extruder", "text", n == 15))
    if n >= 16:
        adapter.append(("erp.json", "text", True if n == 16 else False))

    edge = []
    if n >= 11:
        edge += [("events.json: chamberTemperature", "text", n == 11), ("bindings.json: PRN-01", "text", n == 11)]
    if n == 11:
        edge.append(("× rejects PRN-07: not bound", "reject", True))
    if n >= 13:
        edge.append(("rules.json: > 60 °C -> alarm", "text", n == 13))
    if n >= 14:
        edge.append(("view.json: 40-60 °C blue..red", "text", n == 14))
    if n >= 15:
        edge.append(("+ extruder: alarm > 250 °C", "text", n == 15))
    if n >= 16:
        edge.append(("+ erp: nextOrderFilament", "text", n == 16))
    if n >= 17:
        edge.append(("bindings: + PRN-02, EQ-4712", "text", n == 17))

    event = []
    if n >= 11:
        event += [("print_farm · PRN-01", "head", n == 11), ("chamberTemperature 65 Cel", "text", n == 11)]
    if n >= 13:
        event.append(("+ alarm: yes (> 60)", "text", n == 13))
    if n >= 15:
        event += [(f"nozzleTemperature {240 if n >= 16 else 255} Cel", "text", n in (15, 16)),
                  (f"+ alarm: {'no' if n >= 16 else 'yes'} (> 250)", "text", n in (15, 16)),
                  (f"filamentRemaining {1000 if n >= 16 else 220} g", "text", n in (15, 16)),
                  (f"  material = {'PETG-CF' if n >= 16 else 'PLA'}", "text", n in (15, 16))]
    if n >= 16:
        event += [("erp · EQ-4711", "head", n == 16), ("nextOrderFilament 380 g", "text", n == 16),
                  ("  order, material = PETG-CF", "text", n == 16)]
    if n >= 17:
        event.append(("print_farm · PRN-02: 42 Cel", "head", True))

    client = []
    if n >= 12:
        client += [("PRN-01 -> Printer_01", "head", n == 12), ("live:chamberTemperature 65", "session", n == 12)]
    if n >= 13:
        client.append(("alarm shown, not decided", "text", n == 13))
    if n >= 14:
        client.append(("StatusLight: red", "session", n == 14))
    if n >= 15:
        client += [(f"live:nozzleTemperature {240 if n >= 16 else 255}", "session", n in (15, 16)),
                   (f"live:filamentRemaining {1000 if n >= 16 else 220}", "session", n in (15, 16)),
                   (f"  :material {'PETG-CF' if n >= 16 else 'PLA'}", "session", n in (15, 16))]
    if n >= 16:
        client += [("EQ-4711 -> Printer_01 too", "head", n == 16), ("live:nextOrderFilament 380", "session", n == 16),
                   ("  :order SO-2041 :material", "session", n == 16)]
    if n >= 17:
        client.append(("PRN-02 -> Printer_02: blue", "head", True))
    return [source, adapter, edge, event, client]


def flow_figure(number, title, caption):
    columns, light = flow_lines(number), RED if number >= 14 else GRAY
    top, step = 58, 16
    height = top + 50 + step * max(len(c) for c in columns) + 16
    out = []
    for i, ((x, w, name, sub, first), lines) in enumerate(zip(FLOW_COLUMNS, columns)):
        active, new = number >= first, any(new for _, _, new in lines)
        dash = "" if active else ' stroke-dasharray="5 4"'
        stroke = (NEW_STROKE, "2") if new else (("#94a3b8", "1.2") if active else (MUTED_STROKE, "1.2"))
        out.append(f'<rect x="{x}" y="{top}" width="{w}" height="{height - top}" rx="10" '
                   f'fill="{"white" if active else PANEL}" stroke="{stroke[0]}" stroke-width="{stroke[1]}"{dash}/>'
                   f'<text x="{x + 10}" y="{top + 20}" font-size="13" font-weight="bold"'
                   f'{"" if active else " fill=\"#94a3b8\""}>{escape(name)}</text>'
                   f'<text x="{x + 10}" y="{top + 35}" font-size="10" fill="#62748a">'
                   f'{escape(sub if active else f"from chapter {first}")}</text>')
        if i == 4:  # the printer, with its status light, in the client's corner
            out.append(f'<g transform="translate({x + w - 40},{top + 6}) scale(0.28)">{printer(0, 0, light)}</g>'
                       f'<circle cx="{x + w - 40 + 48 * 0.28:.1f}" cy="{top + 6 + 43 * 0.28:.1f}" r="4.5" '
                       f'fill="{light}" stroke="white" stroke-width="1.2"/>')
        for k, (text, style, fresh) in enumerate(lines):
            y = top + 56 + step * k
            if fresh:
                out.append(f'<rect x="{x + 5}" y="{y - 11}" width="{w - 10}" height="{step - 1}" rx="3" fill="#dbeafe"/>')
            font = f' font-family="{MONO}" font-size="10.5"' if style == "code" else ' font-size="11"'
            color = {"reject": RED, "session": OWNER["session"][0], "head": INK}.get(style, "#334155")
            weight = ' font-weight="bold"' if style in ("head", "reject") else ""
            indent = 12 if text.startswith("  ") else 0  # SVG collapses leading spaces
            out.append(f'<text x="{x + 10 + indent}" y="{y}"{font} fill="{color}"{weight}>{escape(text.strip())}</text>')
        if i < 4:  # arrow to the next column, solid where the flow already runs
            x2 = FLOW_COLUMNS[i + 1][0]
            on = number >= FLOW_COLUMNS[i + 1][4]
            out.append(f'<path d="M{x + w + 3} {top + 24} H{x2 - 4}" stroke="{"#475569" if on else "#b8c6d5"}" '
                       f'stroke-width="1.6"{"" if on else " stroke-dasharray=\"4 3\""}/>'
                       f'<path d="M{x2 - 9} {top + 19} L{x2 - 3} {top + 24} L{x2 - 9} {top + 29}" fill="none" '
                       f'stroke="{"#475569" if on else "#b8c6d5"}" stroke-width="1.6"/>')
    height += 34
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 982 {height}" role="img" '
            f'aria-label="{number:02d} {escape(title)}: {escape(caption)}">'
            f'<rect width="982" height="{height}" rx="14" fill="{PANEL}"/>'
            f'<g font-family="Arial,Helvetica,sans-serif" fill="{INK}">'
            f'<text x="20" y="30" font-size="15" font-weight="bold">{number:02d} / {escape(title)}</text>'
            f'<text x="20" y="46" font-size="10" fill="#62748a">event flow, left to right · '
            f'blue: new in this chapter · red: written to the session layer, never saved</text>'
            f'{"".join(out)}'
            f'<text x="491" y="{height - 14}" text-anchor="middle" font-size="12" fill="#62748a">'
            f'{escape(caption)}</text></g></svg>\n')


def chapter(n):
    """Cumulative state of the twin after chapter n."""
    layers = {"type": "old"}
    for first, owner in ((2, "printer_01"), (3, "shopfloor"), (4, "fleet"), (5, "erp"), (6, "maintenance"),
                         (17, "printer_02"), (18, "planning"), (18, "variants")):
        if n >= first:
            layers[owner] = "old"
    if n == 9 or n >= 12:
        layers["session"] = "old"
    for owner in {1: ["type"], 2: ["printer_01"], 3: ["shopfloor"], 4: ["fleet"], 5: ["erp"], 6: ["maintenance"],
                  9: ["session"], 12: ["session"], 17: ["printer_02"], 18: ["planning", "variants"]}.get(n, []):
        layers[owner] = "new"
    if n == 7:
        layers["erp"] = "muted"

    lines = []
    if n == 1:
        lines += [("Geometry + StatusLight", "type", True), ("no identity: it is a type", None, False)]
    if n >= 2:
        lines.append(("serial SN-2026-001", "printer_01", n == 2))
    if n >= 3:
        lines.append(("placed at (-1.45, 2.4, 0) m", "shopfloor", n == 3))
    if n >= 4:
        lines.append(("print_farm / PRN-01", "fleet", n == 4))
    if n >= 5:
        lines.append(("erp / EQ-4711 (gone while muted)" if n == 7 else "erp / EQ-4711", "erp", n in (5, 7)))
    if n >= 6:
        lines.append(("maintenance / M-0815", "maintenance", n == 6))
    if n == 8:
        lines.append(("index: (print_farm, PRN-01) -> this prim", None, True))
    if n == 9:
        lines.append(("live:chamberTemperature = 65 (by hand)", "session", True))
    if n >= 12:
        lines.append(("live:chamberTemperature 54 -> 65 °C" if n == 12 else "live:chamberTemperature = 65 °C",
                      "session", n == 12))
    if n >= 13:
        lines.append(("alarm: yes (> 60 °C, edge service)", None, n == 13))
    if n >= 14:
        lines.append(("StatusLight: red", "session", n == 14))
    if n >= 15:
        lines.append(("live:nozzleTemperature = 255 °C" if n == 15 else "live:nozzleTemperature = 240 °C", "session", n == 15))
        lines.append(("live:filamentRemaining = 220 g PLA" if n == 15 else "live:filamentRemaining = 1000 g PETG-CF",
                      "session", n in (15, 16)))
    if n >= 16:
        lines.append(("ERP: SO-2041 needs 380 g PETG-CF", "session", n == 16))
    if n >= 17:
        lines.append(("Printer_02: PRN-02, 42 °C, blue", "printer_02", n == 17))
    if n >= 18:
        lines.append(("representation: detailed (switchable)", "variants", True))

    items = None
    if n >= 10:
        items = [("adapters/print_farm.json", n == 10)]
        if n >= 11:
            items += [("events.json: chamberTemperature", n == 11), ("bindings.json: PRN-01", n == 11)]
        if n >= 13:
            items.append(("rules.json: > 60 °C -> alarm", n == 13))
        if n >= 14:
            items.append(("view.json: 40-60 °C blue..red", n == 14))
        if n >= 15:
            items.append(("+ extruder fragment, alarm > 250", n == 15))
        if n >= 16:
            items.append(("+ erp fragment, adapters/erp.json", n == 16))
        if n >= 17:
            items.append(("bindings: + PRN-02, EQ-4712", n == 17))
    return layers, lines, items, RED if n >= 14 else GRAY


TITLES = {1: "Product type", 2: "Physical identity", 3: "Shop-floor placement", 4: "Fleet binding",
          5: "ERP binding", 6: "Maintenance binding", 7: "Inspect and mute", 8: "Resolve identities",
          9: "Session state", 10: "Fleet adapter", 11: "Measurement contract", 12: "Event to stage",
          13: "Alarm rule", 14: "Presentation", 15: "Additional measurement", 16: "Second system",
          17: "Second printer", 18: "Representation variants"}
CAPTIONS = {1: "printer_type.usda: a type, no individual identity",
            2: "printer_01.usda references the type and adds the serial number",
            3: "shopfloor.usda references the physical asset and places it",
            4: "fleet_binding.usda is sublayered by twin.usda; no other file is edited",
            5: "dictionaries compose key by key: both source IDs survive",
            6: "a third integrator, a third layer: the pattern repeats",
            7: "mute a layer: only its opinions disappear",
            8: "the key is (source system, source ID), never a prim path",
            9: "transient state lives in the session layer and is never saved",
            10: "the adapter maps native fields and knows nothing about OpenUSD",
            11: "the edge service accepts only what the contract declares; USD layers unchanged",
            12: "the client joins the event key to the composed sourceIds",
            13: "the edge service decides the alarm once; clients only display it",
            14: "presentation is configured on the edge service and drawn in the session",
            15: "a contract fragment adds a metric; the USD layers stay unchanged",
            16: "a second system resolves to the same prim through its own binding",
            17: "same product type, two physical entities",
            18: "same physical entity, three representations"}

FIGURES = {n: flow_figure(n, TITLES[n], CAPTIONS[n]) if 10 <= n <= 17 else figure(n, TITLES[n], *chapter(n), CAPTIONS[n])
           for n in TITLES}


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
<rect x="40" y="440" width="388" height="26" rx="4" fill="#f8fafc" stroke="#64748b"/><text x="52" y="458">shopfloor.usda (placement)</text>
<text x="40" y="488" font-size="11" fill="#62748a">solid boxes = sublayers of one layer stack</text>
<g stroke="#475569" stroke-width="1.6" fill="none" stroke-dasharray="6 4" marker-end="url(#a)">
<path d="M640 330 V354"/>
</g>
<rect x="502" y="440" width="260" height="30" rx="6" fill="white" stroke="#64748b"/><text x="632" y="460" text-anchor="middle">/World/Shopfloor/Printer_01</text>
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


# ---- workflow swimlane: who brings what, in which phase (chapter numbers in the badges) ----
PHASES = ["Product", "Purchase & install", "Integrate", "Operate", "Extend"]
LANES = [  # (role, colour, [(phase index, label, chapters)])
    ("Printer manufacturer", "#6b5bb5", [(0, "printer type", "01"), (4, "representations", "18")]),
    ("Asset owner", "#2f6fb3", [(1, "serial: printer_01", "02"), (4, "printer_02", "17")]),
    ("Layout planner", "#2f6fb3", [(1, "shop-floor placement", "03"), (4, "place Printer_02", "17")]),
    ("Fleet team", "#3c8a4f", [(2, "fleet binding", "04"), (2, "adapter", "10"), (4, "nozzle sensor", "15")]),
    ("ERP team", "#3c8a4f", [(2, "ERP binding", "05"), (4, "ERP data", "16")]),
    ("Maintenance team", "#3c8a4f", [(2, "maint. binding", "06")]),
    ("Twin integrator", "#0a6f6a", [(2, "twin.usda, index", "04 08"), (2, "session, client", "09 12"),
                                    (2, "base contract", "11")]),
    ("Operations", "#c0271b", [(3, "alarm rule", "13"), (3, "colour scale", "14")]),
    ("Planning app", "#b0731c", [(4, "planning view", "18")]),
]


def workflow():
    left, top, col = 186, 62, 166
    heights = [max(50, 14 + 26 * max(sum(1 for i in items if i[0] == ph) for ph in range(len(PHASES))))
               for _, _, items in LANES]
    width = left + col * len(PHASES) + 16
    height = top + sum(heights) + 44
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" '
           f'aria-label="Swimlanes: who brings which layer or file in which project phase">',
           f'<rect width="{width}" height="{height}" rx="14" fill="{PANEL}"/>',
           f'<g font-family="Arial,Helvetica,sans-serif" fill="{INK}">',
           f'<text x="20" y="30" font-size="16" font-weight="bold">Who brings what, and when</text>']
    for i, phase in enumerate(PHASES):
        x = left + i * col
        out.append(f'<rect x="{x + 2}" y="{top - 22}" width="{col - 4}" height="{sum(heights) + 22}" rx="6" '
                   f'fill="{"#ffffff" if i % 2 == 0 else "#e8eef5"}"/>'
                   f'<text x="{x + col / 2}" y="{top - 7}" text-anchor="middle" font-size="12.5" font-weight="bold">'
                   f'{i + 1} · {escape(phase)}</text>')
    y = top
    for (role, colour, items), row in zip(LANES, heights):
        out.append(f'<rect x="14" y="{y + 8}" width="6" height="{row - 16}" rx="3" fill="{colour}"/>'
                   f'<text x="28" y="{y + row / 2 + 5}" font-size="13.5" font-weight="bold">{escape(role)}</text>'
                   f'<line x1="14" x2="{width - 14}" y1="{y + row}" y2="{y + row}" stroke="#d4dce6"/>')
        slots = {}
        for phase, label, chapters in items:
            n = sum(1 for p, _, _ in items if p == phase)
            k = slots.get(phase, 0)
            slots[phase] = k + 1
            yy = y + (row - n * 26 + 4) / 2 + k * 26
            x = left + phase * col + 7
            badge = 12 + 7 * len(chapters)
            out.append(f'<rect x="{x}" y="{yy}" width="{col - 14}" height="22" rx="5" fill="white" '
                       f'stroke="{colour}" stroke-width="1.4"/>'
                       f'<rect x="{x}" y="{yy}" width="{badge}" height="22" rx="5" fill="{colour}"/>'
                       f'<text x="{x + badge / 2}" y="{yy + 15}" text-anchor="middle" font-size="10.5" '
                       f'font-weight="bold" fill="white">{escape(chapters)}</text>'
                       f'<text x="{x + badge + 6}" y="{yy + 15}" font-size="11">{escape(label)}</text>')
        y += row
    out.append(f'<text x="{width / 2}" y="{height - 14}" text-anchor="middle" font-size="12" fill="#62748a">'
               f'badges = chapters of this tutorial · the tutorial follows dependencies, the project follows phases</text>')
    out.append('</g></svg>\n')
    return "".join(out)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for number, svg in FIGURES.items():
        (OUT / f"{number:02d}.svg").write_text(svg, newline="\n", encoding="utf-8")
    (OUT / "architecture.svg").write_text(ARCH, newline="\n", encoding="utf-8")
    (OUT / "workflow.svg").write_text(workflow(), newline="\n", encoding="utf-8")
    print(f"wrote {len(FIGURES) + 2} SVGs to {OUT}")


if __name__ == "__main__":
    main()
