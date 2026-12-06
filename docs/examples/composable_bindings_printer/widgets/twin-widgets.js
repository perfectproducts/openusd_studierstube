/* Interactive exercises for the composable bindings tutorial.
 *
 * Each widget is a <div class="twin-widget" data-widget="..."> in a chapter page.
 * The color and alarm logic mirrors the real files of the example:
 *   - gradient: contracts/base_14/view.json + scripts/twinlib.py gradient_color (linear RGB, clamped)
 *   - alarm:    contracts/base_14/rules.json (strictly above the threshold, decided by the edge)
 * These are teaching simulations in the browser, not connected to OpenUSD or the service.
 */
(function () {
  "use strict";

  var VIEW = { range: [40, 60], low: [0.05, 0.2, 0.9], high: [0.9, 0.05, 0.02], unknown: [0.5, 0.5, 0.5] };
  var NEUTRAL = "#94a3b8";
  var OWNER = {
    fleet: { color: "#2563eb", file: "fleet_binding.usda", who: "Fleet management integrator", system: "print_farm", id: "PRN-01" },
    erp: { color: "#16a34a", file: "erp_binding.usda", who: "ERP integrator", system: "erp", id: "EQ-4711" },
    maintenance: { color: "#9333ea", file: "maintenance_binding.usda", who: "Maintenance department", system: "maintenance", id: "M-0815" },
  };

  function gradient(value) {
    var t = Math.max(0, Math.min(1, (value - VIEW.range[0]) / (VIEW.range[1] - VIEW.range[0])));
    return VIEW.low.map(function (a, i) { return a + t * (VIEW.high[i] - a); });
  }
  function css(rgb) {
    return "rgb(" + rgb.map(function (c) { return Math.round(c * 255); }).join(",") + ")";
  }
  function usd(rgb) {
    return "(" + rgb.map(function (c) { return +c.toFixed(3); }).join(", ") + ")";
  }
  function el(tag, attrs, children) {
    var node = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (k) {
      if (k === "text") node.textContent = attrs[k];
      else if (k === "html") node.innerHTML = attrs[k];
      else node.setAttribute(k, attrs[k]);
    });
    (children || []).forEach(function (c) { if (c) node.appendChild(c); });
    return node;
  }
  var uid = 0;
  function id(prefix) { uid += 1; return "tw-" + prefix + "-" + uid; }

  /* The isometric printer from the tutorial figures, with a status light. */
  function printer(size) {
    var ns = "http://www.w3.org/2000/svg";
    var svg = document.createElementNS(ns, "svg");
    svg.setAttribute("viewBox", "0 0 130 150");
    svg.setAttribute("width", size || 120);
    svg.setAttribute("aria-hidden", "true");
    svg.innerHTML =
      '<path d="M8 32 L58 6 L122 34 L72 60 Z" fill="#cbd5e1" stroke="#64748b"/>' +
      '<path d="M8 32 L72 60 L72 143 L8 115 Z" fill="#64748b" stroke="#475569"/>' +
      '<path d="M72 60 L122 34 L122 117 L72 143 Z" fill="#94a3b8" stroke="#475569"/>' +
      '<path d="M17 49 L63 69 L63 129 L17 109 Z" fill="#263544" stroke="#94a3b8"/>' +
      '<path d="M24 101 L55 115 L55 120 L24 106 Z" fill="#cbd5e1"/>' +
      '<circle class="tw-glow" cx="60" cy="40" r="11" fill="transparent"/>' +
      '<circle class="tw-light" cx="60" cy="40" r="6" fill="' + NEUTRAL + '" stroke="white" stroke-width="1.5"/>';
    svg.setLight = function (color) {
      svg.querySelector(".tw-light").setAttribute("fill", color || NEUTRAL);
      svg.querySelector(".tw-glow").setAttribute("fill", color ? color : "transparent");
      svg.querySelector(".tw-glow").setAttribute("fill-opacity", color ? "0.25" : "0");
    };
    return svg;
  }

  function slider(min, max, value, marks, onInput) {
    var input = el("input", { type: "range", min: min, max: max, step: 1, value: value, class: "tw-slider" });
    input.addEventListener("input", function () { onInput(+input.value); });
    var scale = el("div", { class: "tw-marks" }, marks.map(function (m) { return el("span", { text: m }); }));
    return { node: el("div", {}, [input, scale]), input: input };
  }
  function checkbox(label, checked, onChange, extraClass) {
    var cid = id("cb");
    var box = el("input", { type: "checkbox", id: cid });
    box.checked = checked;
    box.addEventListener("change", function () { onChange(box.checked); });
    return el("label", { for: cid, class: "tw-check" + (extraClass ? " " + extraClass : "") }, [box, el("span", { html: label })]);
  }
  function card(title, children) {
    var c = el("div", { class: "tw-card" }, children);
    if (title) c.insertBefore(el("div", { class: "tw-title", text: title }), c.firstChild);
    return c;
  }
  function note(text) { return el("p", { class: "tw-note", html: text }); }
  function head(icon, lines) {
    return el("div", { class: "tw-head" }, [icon, el("div", { class: "tw-headtext" }, lines)]);
  }

  /* ---------- chapter 07: toggle binding layers ---------- */
  function bindings(root) {
    var on = { maintenance: true, erp: true, fleet: true };
    var ids = el("div", { class: "tw-ids" });
    var json = el("pre", { class: "tw-code" });
    var count = el("div", { class: "tw-muted" });
    var stack = el("div", { class: "tw-stack" });
    ["maintenance", "erp", "fleet"].forEach(function (key) {
      var o = OWNER[key];
      stack.appendChild(checkbox("<code>" + o.file + "</code><small>" + o.who + "</small>", true, function (v) {
        on[key] = v; render();
      }, "tw-layer"));
      stack.lastChild.style.borderLeftColor = o.color;
    });
    stack.appendChild(el("div", { class: "tw-layer tw-locked", html: "<code>shopfloor.usda</code><small>Spatial context and asset reference (not muted here)</small>" }));
    function render() {
      ids.innerHTML = "";
      var sourceIds = {};
      ["fleet", "erp", "maintenance"].forEach(function (key) {
        if (!on[key]) return;
        var o = OWNER[key];
        sourceIds[o.system] = { id: o.id };
        ids.appendChild(el("div", { style: "color:" + o.color, text: o.system + " / " + o.id }));
      });
      var n = Object.keys(sourceIds).length;
      count.textContent = n + " of 3 source IDs composed";
      var info = { serialNumber: "SN-2026-001" };
      if (n) info.sourceIds = sourceIds;
      json.textContent = "assetInfo = " + JSON.stringify(info, null, 2);
    }
    root.appendChild(card("Mute binding layers", [
      el("div", { class: "tw-muted", text: "Layer stack, strongest on top. Untick a layer to mute it." }),
      stack,
      head(printer(110), [el("strong", { text: "Printer_01" }), el("div", { class: "tw-muted", text: "serial SN-2026-001" }), ids, count]),
      json,
      note("Muting removes only that layer's opinions. The serial number, the geometry and the other bindings stay. In Python this is <code>stage.MuteLayer(identifier)</code>."),
    ]));
    render();
  }

  /* ---------- chapter 09: session layer ---------- */
  function session(root) {
    var temp = 65, composed = true;
    var big = el("div", { class: "tw-big" });
    var state = el("div", { class: "tw-muted" });
    var opinion = el("pre", { class: "tw-code" });
    var s = slider(20, 80, temp, ["20 °C", "40", "60", "80 °C"], function (v) { temp = v; render(); });
    function render() {
      big.textContent = composed ? temp + " °C" : "—";
      state.textContent = composed ? "live:chamberTemperature composed from the session layer" : "no live state: the session layer has no opinion";
      opinion.textContent = composed
        ? 'over "World" { over "Shopfloor" { over "Printer_01" {\n    custom float live:chamberTemperature = ' + temp + "\n} } }"
        : "# session layer is empty";
      s.input.disabled = !composed;
    }
    root.appendChild(card("Author live state in the session layer", [
      head(printer(110), [el("strong", { text: "Printer_01" }), el("div", { class: "tw-muted", text: "print_farm / PRN-01 · simulated" }), big, state]),
      s.node,
      checkbox("Compose the session layer", true, function (v) { composed = v; render(); }),
      el("div", { class: "tw-muted", text: "Session layer opinion" }),
      opinion,
      note("The persistent layers never change. Close the stage and the value is gone. There is no color yet: the light only reacts once a view is configured (chapter 14)."),
    ]));
    render();
  }

  /* ---------- chapter 12: event to stage ---------- */
  function resolver(root) {
    var EVENTS = [
      { label: "print_farm / PRN-01 · 65 °C", system: "print_farm", id: "PRN-01", owner: "fleet", value: "65 Cel" },
      { label: "erp / EQ-4711 · next order needs 380 g PETG-CF", system: "erp", id: "EQ-4711", owner: "erp", value: "380 g PETG-CF" },
      { label: "print_farm / PRN-07 · 61 °C (rejected by the edge)", system: "print_farm", id: "PRN-07", owner: null, value: "61 Cel" },
    ];
    var pick = 0, on = { fleet: true, erp: true };
    var select = el("select", { class: "tw-select", "aria-label": "Event" }, EVENTS.map(function (e, i) {
      return el("option", { value: i, text: e.label });
    }));
    select.addEventListener("change", function () { pick = +select.value; render(); });
    var flow = el("div", { class: "tw-flow" });
    var light = printer(90);
    var layers = el("div", { class: "tw-row" }, ["fleet", "erp"].map(function (key) {
      var c = checkbox("<code>" + OWNER[key].file + "</code>", true, function (v) { on[key] = v; render(); }, "tw-layer");
      c.style.borderLeftColor = OWNER[key].color;
      return c;
    }));
    function step(title, body, cls) {
      return el("div", { class: "tw-step " + (cls || "") }, [el("strong", { html: title }), el("div", { html: body })]);
    }
    function render() {
      var e = EVENTS[pick];
      flow.innerHTML = "";
      if (!e.owner) {
        flow.appendChild(step("Edge", "<code>" + e.system + "/" + e.id + "</code> is not declared in <code>bindings.json</code> → <b>HTTP 400</b>", "tw-bad"));
        flow.appendChild(step("Console / OpenUSD client", "nothing arrives: the event never existed", ""));
        light.setLight(null);
        return;
      }
      var bound = on[e.owner];
      flow.appendChild(step("Edge", "accepted · CloudEvent <code>subject = " + e.id + "</code>", "tw-good"));
      flow.appendChild(step("Console / dashboard", "shows " + e.value + " for <code>" + e.system + "/" + e.id + "</code>", "tw-good"));
      flow.appendChild(step("OpenUSD client: index lookup <code>(" + e.system + ", " + e.id + ")</code>",
        bound ? "→ <code>/World/Shopfloor/Printer_01</code>, value written to the session layer"
              : "→ <b>UNMATCHED</b> (no prim carries this ID). No guess, no fallback.", bound ? "tw-good" : "tw-bad"));
      light.setLight(null);   // no view.json yet: the light stays neutral until chapter 14
    }
    root.appendChild(card("Route an event to the stage", [
      el("div", { class: "tw-muted", text: "Pick an event, then mute a binding layer." }),
      select,
      layers,
      el("div", { class: "tw-head" }, [light, flow]),
      note("The data still reaches the console when the binding is muted. Only the OpenUSD side needs the composed identity."),
    ]));
    render();
  }

  /* ---------- chapter 13: alarm rule ---------- */
  function alarm(root) {
    var temp = 54, threshold = 60;
    var big = el("div", { class: "tw-big" });
    var gauge = el("pre", { class: "tw-code" });
    var badge = el("span", { class: "tw-badge" });
    var s = slider(20, 80, temp, ["20 °C", "40", "60", "80 °C"], function (v) { temp = v; render(); });
    var t = slider(40, 80, threshold, ["threshold 40", "60", "80 °C"], function (v) { threshold = v; render(); });
    function render() {
      var on = temp > threshold;
      big.textContent = temp + " °C";
      badge.textContent = on ? "ALARM" : "no alarm";
      badge.className = "tw-badge " + (on ? "tw-alarm" : "tw-ok");
      gauge.textContent = '{ "printer.chamberTemperature": ' + temp + ',\n  "printer.chamberTemperature.alarm": ' + (on ? 1 : 0) +
        ',\n  "rule": "above", "threshold": ' + threshold + " }";
    }
    root.appendChild(card("The edge decides the alarm", [
      head(printer(110), [el("strong", { text: "Printer_01" }), el("div", { class: "tw-muted", text: "print_farm / PRN-01 · simulated" }), big, badge]),
      s.node,
      el("div", { class: "tw-muted", text: "rules.json threshold (strictly above)" }),
      t.node,
      el("div", { class: "tw-muted", text: "Gauges in the public event" }),
      gauge,
      note("Try exactly 60 °C with threshold 60: no alarm. The edge evaluates once. Clients display the result and never compute it themselves."),
    ]));
    render();
  }

  /* ---------- chapter 14: view.json gradient (the chat's step 14 card) ---------- */
  function view(root) {
    var temp = 54, composed = true;
    var big = el("div", { class: "tw-big" });
    var dot = el("span", { class: "tw-dot" });
    var dotLabel = el("span", { class: "tw-muted" });
    var alarmLine = el("div", { class: "tw-muted" });
    var opinion = el("pre", { class: "tw-code" });
    var icon = printer(120);
    var bar = el("div", { class: "tw-gradient" });
    bar.style.background = "linear-gradient(90deg," + css(VIEW.low) + "," + css(VIEW.high) + ")";
    var s = slider(20, 80, temp, ["20 °C", "40", "60", "80 °C"], function (v) { temp = v; render(); });
    function render() {
      var rgb = composed ? gradient(temp) : VIEW.unknown;
      big.textContent = temp + " °C";
      icon.setLight(composed ? css(rgb) : null);
      dot.style.background = composed ? css(rgb) : NEUTRAL;
      dotLabel.textContent = composed ? "Live display color" : "No view: the light stays neutral";
      alarmLine.textContent = "Alarm (rules.json, > 60 °C): " + (temp > 60 ? "yes" : "no");
      opinion.textContent = composed
        ? 'over "StatusLight" {\n    color3f[] primvars:displayColor = [' + usd(rgb) + "]\n}"
        : "# no presentation opinion";
    }
    root.appendChild(card(null, [
      head(icon, [el("strong", { text: "Printer_01" }), el("div", { class: "tw-muted", text: "print_farm / PRN-01" }), big,
        el("div", { class: "tw-inline" }, [dot, dotLabel]), alarmLine]),
      s.node,
      bar,
      el("div", { class: "tw-ends" }, [el("span", { text: "40 °C" }), el("span", { text: "60 °C" })]),
      checkbox("Compose <code>view.json</code>", true, function (v) { composed = v; render(); }),
      el("div", { class: "tw-muted", text: "Presentation layer under the session layer" }),
      opinion,
      note("The visualization client authors the status light's display color into the session layer. Same formula as <code>twinlib.gradient_color</code>: linear, clamped to 40–60 °C."),
    ]));
    render();
  }

  /* ---------- chapter 17: two printers ---------- */
  function fleet(root) {
    var row = el("div", { class: "tw-row tw-two" });
    [["Printer_01", "SN-2026-001 · PRN-01 · EQ-4711", 65], ["Printer_02", "SN-2026-002 · PRN-02 · EQ-4712", 42]].forEach(function (p) {
      var temp = p[2];
      var icon = printer(90);
      var big = el("div", { class: "tw-big" });
      var s = slider(20, 80, temp, ["20", "50", "80 °C"], function (v) { temp = v; render(); });
      function render() {
        big.textContent = temp + " °C";
        icon.setLight(css(gradient(temp)));
      }
      row.appendChild(el("div", { class: "tw-sub" }, [head(icon, [el("strong", { text: p[0] }), el("div", { class: "tw-muted", text: p[1] }), big]), s.node]));
      render();
    });
    root.appendChild(card("One product type, two physical entities", [
      row,
      note("Same geometry, same <code>view.json</code> rule, different identities. Each reading finds its own printer through its own source ID."),
    ]));
  }

  /* ---------- chapter 18: representation variants (uses the rendered images inside the div) ---------- */
  function variants(root) {
    var imgs = Array.prototype.slice.call(root.querySelectorAll("img"));
    var names = ["detailed", "simplified", "simulation"];
    var stage = el("div", { class: "tw-variant-img" });
    imgs.forEach(function (img) { stage.appendChild(img); });
    Array.prototype.slice.call(root.children).forEach(function (c) { if (c !== stage) c.remove(); });
    var choice = 0;
    var group = id("rep");
    var radios = el("div", { class: "tw-row" }, names.map(function (n, i) {
      var rid = id("r");
      var r = el("input", { type: "radio", name: group, id: rid, value: i });
      r.checked = i === 0;
      r.addEventListener("change", function () { choice = i; render(); });
      return el("label", { for: rid, class: "tw-check" }, [r, el("span", { text: n })]);
    }));
    var sel = el("pre", { class: "tw-code" });
    function render() {
      imgs.forEach(function (img, i) { img.style.display = i === choice ? "block" : "none"; });
      sel.textContent = 'over "Printer_01" (\n    variants = { string representation = "' + names[choice] + '" }\n)';
    }
    var stable = el("div", { class: "tw-ids" }, ["serial SN-2026-001", "print_farm / PRN-01 · erp / EQ-4711 · maintenance / M-0815",
      "StatusLight at the same path", "live:chamberTemperature = 65 °C (session)", "placed at (-1.45, 2.4, 0) m"].map(function (t) {
      return el("div", { text: "✓ " + t });
    }));
    root.appendChild(card("Switch the representation", [
      radios, stage,
      el("div", { class: "tw-muted", text: "Selection (planning_view.usda or the session layer)" }), sel,
      el("div", { class: "tw-muted", text: "Unchanged by the switch" }), stable,
    ]));
    render();
  }

  var WIDGETS = { bindings: bindings, session: session, resolver: resolver, alarm: alarm, view: view, fleet: fleet, variants: variants };

  function init() {
    document.querySelectorAll(".twin-widget[data-widget]").forEach(function (root) {
      if (root.dataset.ready) return;
      var make = WIDGETS[root.dataset.widget];
      if (!make) return;
      root.dataset.ready = "1";
      make(root);
    });
  }
  if (window.document$ && window.document$.subscribe) window.document$.subscribe(init);
  else if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
