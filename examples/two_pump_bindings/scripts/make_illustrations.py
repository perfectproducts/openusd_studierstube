"""Generate the chapter illustrations (conceptual SVGs) for the MkDocs pages.

    uv run scripts/make_illustrations.py

Writes docs/examples/two_pump_bindings/img/NN.svg and architecture.svg. The figures
are conceptual, not renders of the scene.
"""
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent.parent
OUT = HERE.parent.parent / "docs" / "examples" / "two_pump_bindings" / "img"

INK, PANEL, MUTED, NEW, PIPE = "#172b42", "#f0f5fa", "#b8c6d5", "#2563eb", "#0a6f6a"
GREEN, RED, AMBER, GRAY, BLUE = "#178a46", "#d92d20", "#e8920b", "#94a3b8", "#2f5fd0"


def loop(p101=GRAY, p102=GRAY, cdu=GRAY, show_sym=False, hi=()):
    """The cooling loop: chiller -> P-101 / P-102 in parallel -> CDU, plus an optional P&ID symbol."""
    def box(x, y, w, h, fill, label, key):
        stroke = NEW if key in hi else "#64748b"
        width = 2.5 if key in hi else 1.2
        return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="5" fill="{fill}" stroke="{stroke}" '
                f'stroke-width="{width}"/><text x="{x + w / 2}" y="{y + h / 2 + 4}" text-anchor="middle" '
                f'font-size="11" fill="white" font-weight="bold">{escape(label)}</text>')
    parts = [
        f'<path d="M78 128 H104 V82 H128 M104 128 V174 H128 M188 82 H214 V128 H240 M188 174 H214 V128" '
        f'stroke="{PIPE}" stroke-width="3" fill="none"/>',
        f'<path d="M270 160 V200 H46 V150" stroke="{PIPE}" stroke-width="2" fill="none" stroke-dasharray="5 4"/>',
        box(20, 106, 58, 44, "#64748b", "Chiller", "chiller"),
        box(128, 64, 60, 36, p101, "P-101", "p101"),
        box(128, 156, 60, 36, p102, "P-102", "p102"),
        box(240, 100, 60, 60, cdu, "CDU-01", "cdu"),
    ]
    if show_sym:
        stroke = NEW if "sym" in hi else "#64748b"
        parts.append(f'<path d="M158 222 l14 14 l-14 14 l-14 -14 z" fill="{p101}" stroke="{stroke}" stroke-width="2"/>'
                     f'<text x="180" y="240" font-size="10" fill="{INK}">P_101_sym</text>')
    return "".join(parts)


def stack(rows):
    parts = []
    top = 40 + 36 * max(0, 5 - len(rows)) // 2
    for i, (text, new) in enumerate(rows):
        y = top + 36 * i
        stroke, width = (NEW, 2) if new else (MUTED, 1)
        parts.append(f'<rect x="340" y="{y}" width="400" height="29" rx="5" fill="white" stroke="{stroke}" '
                     f'stroke-width="{width}"/><text x="353" y="{y + 19}" font-size="13">{escape(text)}</text>')
        if new:
            parts.append(f'<text x="730" y="{y + 19}" font-size="11" text-anchor="end" fill="{NEW}">new</text>')
    return "".join(parts)


def frame(title, inner, caption):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 270" role="img" '
            f'aria-label="{escape(title)}: {escape(caption)}">'
            f'<rect width="760" height="270" rx="14" fill="{PANEL}"/>'
            f'<g font-family="Arial,Helvetica,sans-serif" fill="{INK}">'
            f'<text x="20" y="28" font-size="14" font-weight="bold">{escape(title)}</text>{inner}'
            f'<text x="380" y="262" text-anchor="middle" font-size="12" fill="#62748a">{escape(caption)}</text>'
            f'</g></svg>\n')


def fig(n, title, rows, caption, **kw):
    return frame(f"{n:02d} / {title}", loop(**kw) + stack(rows), caption)


B = ("P-101 · bms = fws-bms:device/2101", False)
FIGURES = {
    1: fig(1, "Pump type", [("StratosGIGA2: geometry + wilo_product (type)", True)],
           "pump_type.usda: what every pump of this model has", hi=("p101", "p102"), p101=BLUE, p102=BLUE),
    2: fig(2, "Planned hall", [("pump type (manufacturer)", False), ("placement + aif_location + role", True)],
           "as_planned.usda references the type twice", hi=("p101", "p102", "cdu", "chiller")),
    3: fig(3, "P&ID symbol", [("3D P_101 · aif_location AIF-01/FWS/L1/P-101", False),
                              ("P_101_sym · same location · role = symbol", True)],
           "schematics.usda: a second placement of the same pump", show_sym=True, hi=("sym",)),
    4: fig(4, "As built", [("aif_location, role (planner)", False), ("wilo_product (manufacturer)", False),
                           ("bms + wilo_asset SN-A1001 (commissioning)", True)],
           "as_built.usda: which BMS device and which unit", show_sym=True, hi=("p101", "p102", "sym")),
    5: fig(5, "CDU overlay", [B, ("P-102 · bms = fws-bms:device/2102", False), ("CDU-01 · bms = fws-bms:device/3001", True)],
           "bms_overlay.usda: the only identity we author", show_sym=True, hi=("cdu",)),
    6: fig(6, "Contract", [("events.json: pump.v1 + cdu.v1, 3 assets", True), ("bindings.json: 3 labels", True)],
           "the edge accepts only what is declared", show_sym=True),
    7: fig(7, "BMS adapter", [("results.csv row = one BMS scan", False), ("bms_points.json: columns, scale, offset", True),
                              ("m3/h -> L/min · degC -> K", True)], "the adapter converts once; nobody else reads the CSV",
           show_sym=True),
    8: fig(8, "Who decides", [("pump.trip, standbyRunning: alarm = source (BMS)", True),
                              ("TCS supply > 318.15 K: edge rule", True)],
           "every alarm has exactly one owner", p101=RED, cdu=RED, show_sym=True, hi=("p101", "cdu")),
    9: fig(9, "Fault codes", [("F101 PUMP_TRIP · alarm", True), ("W201 STANDBY_RUNNING · warning", True),
                              ("A301 TCS_SUPPLY_HIGH · alarm", True)],
           "view.json gives alarms a meaning, never a decision", p101=RED, p102=AMBER, cdu=RED, show_sym=True),
    10: fig(10, "Values and colors", [("aif:runtime:speed = 3074 rpm (physical only)", True),
                                      ("displayColor: green / red / amber, CDU gradient", True)],
            "session sublayers; scene files untouched", p101=GREEN, p102=GREEN, cdu="#4229ae", show_sym=True,
            hi=("p101", "p102", "cdu")),
    11: fig(11, "The trip", [("t=180.52 F101 P-101 trips", True), ("t=181.52 A301 TCS > 45 degC", True),
                             ("t=195.52 W201 P-102 runs", True), ("t=200.02 A301 clears", True)],
            "four processes, one story", p101=RED, p102=AMBER, cdu=BLUE, show_sym=True),
    12: fig(12, "Survives", [("rename P_101 -> P_101_renamed: still bound", True), ("3D + symbol: one pump", True),
                             ("SN-A1001 -> SN-A1003: same BMS slot", True)],
            "the binding is the BMS ID, not the path or the unit", p101=GREEN, show_sym=True, hi=("p101", "sym")),
    13: fig(13, "Passport", [("templates: IDTA 02006 / 02023 / 02005, meaning only", True),
                             ("type layer: values common to the model", True),
                             ("SN-A1001: own values; specializes the type", True)],
            "sourceIds.wilo_asset leads from the pump to its passport", p101=BLUE, p102=BLUE, show_sym=True,
            hi=("p101", "p102")),
    14: fig(14, "Outlook", [("fmu-cosim: where results.csv comes from", True),
                            ("dpp-metadata: passports from AAS, SyncTwin, Omniverse", True)],
            "two more branches of the same repository", show_sym=True),
}

ARCH = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 430" role="img"
 aria-label="Architecture: results.csv feeds the BMS replay adapter, the edge service and event bus, then console, HTML and USD clients; the USD client joins BMS IDs to the composed scene">
<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
<path d="M0 0 10 5 0 10z" fill="#475569"/></marker></defs>
<rect width="960" height="430" rx="14" fill="{PANEL}"/>
<g font-family="Arial,Helvetica,sans-serif" font-size="13" fill="{INK}">
<text x="24" y="30" font-size="15" font-weight="bold">Live half (reference sample core, unchanged)</text>
<rect x="24" y="52" width="150" height="56" rx="6" fill="white" stroke="#b8c6d5"/><text x="99" y="76" text-anchor="middle">results.csv</text><text x="99" y="94" text-anchor="middle" font-size="11">co-simulation = field bus</text>
<rect x="206" y="52" width="150" height="56" rx="6" fill="white" stroke="#64748b"/><text x="281" y="76" text-anchor="middle">bms_replay.py</text><text x="281" y="94" text-anchor="middle" font-size="11">bms_points.json · units</text>
<rect x="388" y="40" width="200" height="80" rx="6" fill="white" stroke="{NEW}" stroke-width="2"/><text x="488" y="64" text-anchor="middle" font-weight="bold">edge service</text><text x="488" y="84" text-anchor="middle" font-size="12">events · rules · bindings · view</text><text x="488" y="102" text-anchor="middle" font-size="12">edge rule + source alarms</text>
<rect x="620" y="52" width="120" height="56" rx="6" fill="white" stroke="#64748b"/><text x="680" y="76" text-anchor="middle">event bus</text><text x="680" y="94" text-anchor="middle" font-size="11">SSE snapshot + live</text>
<rect x="776" y="34" width="160" height="30" rx="6" fill="white" stroke="#b8c6d5"/><text x="856" y="54" text-anchor="middle">console --transitions</text>
<rect x="776" y="72" width="160" height="30" rx="6" fill="white" stroke="#b8c6d5"/><text x="856" y="92" text-anchor="middle">HTML dashboard</text>
<rect x="776" y="110" width="160" height="40" rx="6" fill="white" stroke="{NEW}" stroke-width="2"/><text x="856" y="128" text-anchor="middle" font-weight="bold">USD client</text><text x="856" y="143" text-anchor="middle" font-size="11">match_bindings + colors</text>
<g stroke="#475569" stroke-width="1.6" fill="none" marker-end="url(#a)"><path d="M174 80 H204"/><path d="M356 80 H386"/><path d="M588 80 H618"/><path d="M740 70 H756 V49 H774"/><path d="M740 80 H774 V87"/><path d="M740 90 H756 V130 H774"/></g>
<text x="24" y="200" font-size="15" font-weight="bold">Spatial half: one prim, several owners</text>
<rect x="24" y="214" width="420" height="200" rx="8" fill="white" stroke="#b8c6d5"/>
<text x="40" y="236" font-weight="bold">two_pump_bindings.usda (strongest first)</text>
<rect x="40" y="246" width="388" height="26" rx="4" fill="#fff7ed" stroke="#d97706"/><text x="52" y="264">session · aif:runtime:* values, display colors</text>
<rect x="40" y="276" width="388" height="24" rx="4" fill="#f8fafc" stroke="#b8c6d5"/><text x="52" y="293">bms_overlay.usda · CDU bms ID (ours)</text>
<rect x="40" y="304" width="388" height="24" rx="4" fill="#f8fafc" stroke="#b8c6d5"/><text x="52" y="321">as_built.usda · bms, wilo_asset (commissioning)</text>
<rect x="40" y="332" width="388" height="24" rx="4" fill="#f8fafc" stroke="#b8c6d5"/><text x="52" y="349">schematics.usda · P_101_sym (P&amp;ID)</text>
<rect x="40" y="360" width="388" height="24" rx="4" fill="#f8fafc" stroke="#b8c6d5"/><text x="52" y="377">as_planned.usda · placement, aif_location, role</text>
<text x="40" y="402" font-size="11" fill="#62748a">as_planned references pump_type.usda (manufacturer, wilo_product)</text>
<rect x="500" y="250" width="436" height="150" rx="8" fill="white" stroke="#64748b"/>
<text x="516" y="274" font-weight="bold">/AIF/Hall1/FWS/Loop1/P_101 · composed sourceIds</text>
<text x="516" y="298" font-family="monospace" font-size="12">wilo_product  …/type/2204744        (type)</text>
<text x="516" y="318" font-family="monospace" font-size="12">aif_location  AIF-01/FWS/L1/P-101</text>
<text x="516" y="338" font-family="monospace" font-size="12">role          physical</text>
<text x="516" y="358" font-family="monospace" font-size="12" fill="{NEW}" font-weight="bold">bms           fws-bms:device/2101  ← live</text>
<text x="516" y="378" font-family="monospace" font-size="12">wilo_asset    …/SN-A1001           (unit)</text>
<path d="M856 150 V230 H718 V248" stroke="#d97706" stroke-width="2" fill="none" marker-end="url(#a)"/>
<text x="700" y="224" font-size="12" fill="#b45309" text-anchor="end">join (bms, id) → prims; write session state</text>
</g></svg>
'''


# ---- workflow swimlane: who brings what, in which phase (chapter numbers in brackets) ----
PHASES = ["Product", "Design", "Build & commission", "Integrate", "Operate", "Service"]
LANES = [  # (role, colour, [(phase index, label, chapters)])
    ("Pump manufacturer", "#6b5bb5", [(0, "pump type asset", "01"), (0, "type passport", "13"),
                                      (2, "serial passports", "13"), (5, "new unit passport?", "13")]),
    ("Plant planner", "#2f6fb3", [(1, "as_planned: slots", "02"), (4, "re-plan, rename", "12")]),
    ("P&ID drafter", "#2f6fb3", [(1, "schematics", "03")]),
    ("Simulation engineer", "#b0731c", [(1, "co-simulation", "14")]),
    ("Commissioning + BMS", "#3c8a4f", [(2, "as_built", "04"), (2, "points, trip logic", "07 08")]),
    ("Twin integrator", "#0a6f6a", [(3, "CDU overlay", "05"), (3, "contract, adapter", "06 07"),
                                    (3, "values, colours", "10")]),
    ("Facility operations", "#c0271b", [(3, "limit, fault codes", "08 09"), (4, "runs the trip", "11")]),
    ("Service", "#566672", [(5, "as_serviced", "12")]),
]


def workflow():
    left, top, col = 196, 62, 166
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
            h = 22
            yy = y + (row - n * 26 + 4) / 2 + k * 26
            x = left + phase * col + 7
            badge = 12 + 7 * len(chapters)
            out.append(f'<rect x="{x}" y="{yy}" width="{col - 14}" height="{h}" rx="5" fill="white" '
                       f'stroke="{colour}" stroke-width="1.4"/>'
                       f'<rect x="{x}" y="{yy}" width="{badge}" height="{h}" rx="5" fill="{colour}"/>'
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
        (OUT / f"{number:02d}.svg").write_text(svg, encoding="utf-8", newline="\n")
    (OUT / "architecture.svg").write_text(ARCH, encoding="utf-8", newline="\n")
    (OUT / "workflow.svg").write_text(workflow(), encoding="utf-8", newline="\n")
    print(f"wrote {len(FIGURES) + 1} SVGs to {OUT}")


if __name__ == "__main__":
    main()
