// Co-simulation FMU: iTNC-530-style path controller for the ABENE VHF-680 CNC.
// Klartext program -> look-ahead velocity planning -> axis servo loops -> joint positions.
#define FMI2_IMPLEMENT
#include "fmi2_model.h"
#include "klartext.h"

const char* const fmi2x::GUID = CNC_GUID;

struct Controller : fmi2x::Model {
    // parameters
    std::string programFile; double datumX = -50, datumY = -75, datumZ = 170;
    double rapidXY = 6000, rapidZ = 4000, accel = 1.2, tolerance = 0.01, kv = 80, sMin = 55, sMax = 5000, spinupRate = 2500, toolChangeTime = 6, defaultGauge = 110, noseHeight = 600;
    int enforceLimits = 1;
    // inputs
    double feedOverride = 100, spindleOverride = 100; int start = 1, hold = 0;
    // outputs
    double x = 0, y = 0, z = 250, qx = 0, qy = 0, qz = 0, rpm = 0, spindleAngle = 0, feedAct = 0, progress = 0, tR = 0, tL = 0, tR2 = 0, trackErr = 0, estTime = 0, tcp0x = 0, bn[3]{}, bx[3]{};
    int tool = 0, block = 0, running = 0, finished = 0, spindleOn = 0, coolant = 0, changing = 0, rapid = 0, errorCode = 0; std::string message = "", blockText = "";

    kt::Interpreter k; std::vector<double> ve, vm; size_t i = 0; double s = 0, v = 0, wait = 0; bool waiting = false; double c[3] = {0, 0, 250}, a[3] = {0, 0, 250}; double total = 0, done = 0, Ls = 0; // Ls: gauge length seen by the knee, slewed during a tool change

    Controller() {
        S("programFile", &programFile, "parameter", "Klartext (.H) program; empty = bundled christmas tree in resources");
        R("datumX", &datumX, "parameter", "mm", "Workpiece zero relative to table centre, X"); R("datumY", &datumY, "parameter", "mm", "Workpiece zero relative to table centre, Y"); R("datumZ", &datumZ, "parameter", "mm", "Workpiece zero above table surface");
        R("rapidXY", &rapidXY, "parameter", "mm/min", "Rapid traverse X,Y (data sheet 6000)"); R("rapidZ", &rapidZ, "parameter", "mm/min", "Rapid traverse Z (data sheet 4000)");
        R("acceleration", &accel, "parameter", "m/s2", "Path acceleration (assumed)"); R("pathTolerance", &tolerance, "parameter", "mm", "Corner deviation used for look-ahead");
        R("servoKv", &kv, "parameter", "1/s", "Position loop gain (assumed)"); R("spindleMin", &sMin, "parameter", "1/min", "Minimum spindle speed (data sheet 55)"); R("spindleMax", &sMax, "parameter", "1/min", "Maximum spindle speed (data sheet 5000)");
        R("spindleRamp", &spinupRate, "parameter", "1/(min.s)", "Spindle acceleration (assumed)"); R("toolChangeTime", &toolChangeTime, "parameter", "s", "Manual tool change duration (hydraulic drawbar, no magazine)");
        R("defaultGaugeLength", &defaultGauge, "parameter", "mm", "Physical gauge length used when TOOL DEF has L0"); R("noseHeight", &noseHeight, "parameter", "mm", "Spindle nose above table surface at Z-joint = 0");
        B("enforceLimits", &enforceLimits, "parameter", "Reject programs that leave the travel range");
        R("feedOverride", &feedOverride, "input", "%", "Feed override potentiometer"); R("spindleOverride", &spindleOverride, "input", "%", "Spindle override potentiometer"); B("start", &start, "input", "NC start"); B("hold", &hold, "input", "NC stop (feed hold)");
        R("x", &x, "output", "mm", "Actual tool tip position in workpiece coordinates"); R("y", &y, "output", "mm", "Actual tool tip position"); R("z", &z, "output", "mm", "Actual tool tip position");
        R("jointX", &qx, "output", "m", "Table X joint position"); R("jointY", &qy, "output", "m", "Ram Y joint position"); R("jointZ", &qz, "output", "m", "Knee Z joint position");
        R("spindleSpeed", &rpm, "output", "1/min", "Actual spindle speed"); R("spindleAngle", &spindleAngle, "output", "deg", "Spindle angle (wrapped)"); R("feed", &feedAct, "output", "mm/min", "Actual path feed"); R("progress", &progress, "output", "", "Program progress by path length 0..1");
        R("toolRadius", &tR, "output", "mm", "Active tool radius"); R("toolLength", &tL, "output", "mm", "Physical gauge length"); R("toolCornerRadius", &tR2, "output", "mm", "Tool corner radius R2"); R("followingError", &trackErr, "output", "mm", "Servo following error");
        const char* mn[] = {"stockMinX", "stockMinY", "stockMinZ"}; const char* mx[] = {"stockMaxX", "stockMaxY", "stockMaxZ"}; for (int j = 0; j < 3; j++) { R(mn[j], &bn[j], "output", "mm", "BLK FORM 0.1"); R(mx[j], &bx[j], "output", "mm", "BLK FORM 0.2"); }
        I("toolNumber", &tool, "output", "Active tool number"); I("programLine", &block, "output", "Active source line"); I("errorCode", &errorCode, "output", "0 ok, 1 program error, 2 travel limit");
        B("running", &running, "output", "Program running"); B("finished", &finished, "output", "Program end reached"); B("spindleOn", &spindleOn, "output", "Spindle enabled"); B("coolantOn", &coolant, "output", "Coolant enabled"); B("toolChanging", &changing, "output", "Operator is changing the tool"); B("rapid", &rapid, "output", "Rapid traverse active");
        S("message", &message, "output", "Controller message"); S("blockText", &blockText, "output", "Active NC block");
    }
    double vmax(const kt::Seg& g, double u) const { double d[3]; g.dir(u, d); double r = 1e9; const double lim[3] = {rapidXY / 60, rapidXY / 60, rapidZ / 60}; for (int j = 0; j < 3; j++) if (fabs(d[j]) > 1e-9) r = std::min(r, lim[j] / fabs(d[j])); return r; }
    double gauge(const kt::State& t) const { return t.toolL > 0 ? t.toolL : defaultGauge; }
    void joints(double X, double Y, double Z, double L, double q[3]) const { q[0] = -(X + datumX) / 1000; q[1] = (Y + datumY) / 1000; q[2] = (noseHeight - datumZ - Z - L) / 1000; }
    void init() override {
        std::string f = programFile.empty() ? resources + "/xmas_tree.h" : programFile; k.toolChangeTime = toolChangeTime;
        try { k.load(f); } catch (const std::exception& e) { errorCode = 1; message = e.what(); log(fmi2Error, "%s", e.what()); throw; }
        for (int j = 0; j < 3; j++) { bn[j] = k.bmin[j]; bx[j] = k.bmax[j]; }
        auto& p = k.path; size_t n = p.size(); ve.assign(n + 1, 0); vm.assign(n, 0); double A = accel * 1000;
        for (size_t j = 0; j < n; j++) { auto& g = p[j]; if (g.kind != kt::MOVE) continue; k_check(g); double m = g.arc ? std::min({vmax(g, 0), vmax(g, .5), vmax(g, .25), rapidXY / 60}) : vmax(g, 0);
            if (!g.st.rapid) { if (g.st.feed <= 0) fail(1, "line " + std::to_string(g.st.line) + ": no feed rate programmed"); m = std::min(m, g.st.feed); } if (g.arc && g.R > 0) m = std::min(m, sqrt(A * g.R)); vm[j] = m; total += g.length(); }
        for (size_t j = 1; j < n; j++) { auto &g = p[j - 1], &h = p[j]; if (g.kind != kt::MOVE || h.kind != kt::MOVE) continue; double d[3], e[3]; g.dir(1, d); h.dir(0, e); double co = d[0] * e[0] + d[1] * e[1] + d[2] * e[2]; double vj;
            if (co > 0.999999) vj = 1e9; else if (co < -0.99) vj = 0; else { double sh = sqrt((1 + co) / 2); vj = sqrt(A * tolerance * sh / std::max(1e-9, 1 - sh)); } if (g.st.rapid != h.st.rapid && co < 0.999) vj = 0; /* exact stop between feed and rapid */ ve[j] = std::min({vj, vm[j - 1], vm[j]}); }
        for (size_t j = n; j-- > 0;) if (p[j].kind == kt::MOVE) ve[j] = std::min(ve[j], sqrt(ve[j + 1] * ve[j + 1] + 2 * A * p[j].length()));
        for (size_t j = 0; j < n; j++) estTime += p[j].kind == kt::MOVE ? p[j].length() / std::max(1e-6, vm[j]) : p[j].dwell;
        message = "Program " + k.name + " loaded, " + std::to_string(n) + " path elements"; publish(0);
    }
    [[noreturn]] void fail(int code, const std::string& m) { errorCode = code; message = m; throw std::runtime_error(m); }
    void k_check(const kt::Seg& g) { if (!enforceLimits) return; for (double u : {0.25, 0.5, 0.75, 1.0}) { double X, Y, Z, q[3]; g.at(u, X, Y, Z); joints(X, Y, Z, gauge(g.st), q);
            const char* ax = fabs(q[0]) > .4 + 1e-9 ? "X" : fabs(q[1]) > .255 + 1e-9 ? "Y" : q[2] < -1e-9 || q[2] > .475 + 1e-9 ? "Z" : nullptr; if (ax) fail(2, "line " + std::to_string(g.st.line) + ": limit switch " + ax + " (target outside travel range)"); } }
    void step(double, double h) override {
        const double dt = 0.001; int n = std::max(1, (int)std::lround(h / dt)); double d = h / n; double x0 = a[0], y0 = a[1], z0 = a[2];
        for (int j = 0; j < n; j++) tick(d);
        feedAct = sqrt(pow(a[0] - x0, 2) + pow(a[1] - y0, 2) + pow(a[2] - z0, 2)) / h * 60; publish(h);
    }
    void tick(double dt) {
        auto& p = k.path; double A = accel * 1000, prev[3] = {c[0], c[1], c[2]}; bool go = start && !hold && !errorCode; running = go && i < p.size(); finished = i >= p.size();
        double target = 0; if (i < p.size()) { const auto& t = p[i].st; target = t.spindle ? std::clamp(t.S * spindleOverride / 100, sMin, sMax) : 0; }
        rpm += std::clamp(target - rpm, -spinupRate * dt, spinupRate * dt); spindleAngle = fmod(spindleAngle + rpm * 6 * dt, 360.0);
        if (go && i < p.size()) {
            double rem = dt; int g0 = 0;
            while (rem > 1e-12 && i < p.size() && ++g0 < 2000) { const kt::Seg& g = p[i];
                if (g.kind != kt::MOVE) { v = 0; wait += rem; rem = 0; if (wait >= g.dwell) { wait = 0; i++; s = 0; } break; }
                if (!g.st.rapid && g.st.spindle && rpm < 0.95 * target) { v = 0; break; }           // wait for spindle at speed
                double L = g.length(), ov = std::clamp(feedOverride, 0., 150.) / 100, m = std::min(vm[i] * ov, vmax(g, .5)); double lim = sqrt(ve[i + 1] * ve[i + 1] + 2 * A * std::max(0., L - s));
                v = std::min({v + A * rem, m, lim}); if (v < 0.02) v = std::min(0.02, m); if (v <= 0) break; double ds = v * rem;
                if (s + ds >= L - 1e-9) { rem -= (L - s) / v; done += L - s; s = 0; g.at(1, c[0], c[1], c[2]); i++; } else { s += ds; done += ds; rem = 0; g.at(s / L, c[0], c[1], c[2]); } } }
        else v = 0;
        { size_t j = std::min(i, p.size() - 1); double Lt = p[j].st.tool ? gauge(p[j].st) : defaultGauge; if (Ls <= 0) Ls = Lt; Ls += std::clamp(Lt - Ls, -60 * dt, 60 * dt); }
        double e2 = 0; for (int j = 0; j < 3; j++) { double vc = (c[j] - prev[j]); a[j] += vc + (prev[j] - a[j]) * std::min(1., kv * dt) - vc * 0.02; e2 += pow(c[j] - a[j], 2); } trackErr = sqrt(e2);
    }
    void publish(double) {
        x = a[0]; y = a[1]; z = a[2]; const auto& p = k.path; size_t j = std::min(i, p.empty() ? 0 : p.size() - 1); if (p.empty()) return; const auto& t = p[j].st; tool = t.tool; block = t.line; spindleOn = rpm > 1; coolant = t.coolant && !finished; changing = i < p.size() && p[i].kind == kt::TOOLCHANGE; rapid = t.rapid && !finished; tR = 0; tR2 = 0;
        auto q = k.tools.find(tool); if (q != k.tools.end()) { tR = q->second.R; tR2 = q->second.R2; } tL = tool ? gauge(t) : defaultGauge; double J[3]; joints(x, y, z, Ls > 0 ? Ls : tL, J); qx = J[0]; qy = J[1]; qz = J[2]; progress = total > 0 ? done / total : 1; finished = i >= p.size(); if (finished) running = 0;
        if (block > 0 && block <= (int)k.source.size()) { blockText = k.source[block - 1]; while (!blockText.empty() && (blockText.back() == '\r' || blockText.back() == ' ')) blockText.pop_back(); }
    }
};
fmi2x::Model* fmi2x::create() { return new Controller; }
