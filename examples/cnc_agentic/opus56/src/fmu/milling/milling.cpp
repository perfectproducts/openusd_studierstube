// Co-simulation FMU: material removal as a continuous boolean subtraction on a signed distance field.
//
//   stock(p) <- max( stock(p), -sweep(p) )      d < 0 inside material
//
// sweep(p) is the distance to the volume swept by the tool between two communication points:
//   sweep(p) = min over t in [0,1] of tool(p - (a + t (b-a)))
// All supported cutters are convex, so tool() is convex along the motion and the minimum is found
// exactly by golden-section search: no stamping, no scallops from the step size, any tool axis.
//
// Every grid node also keeps the unit normal of the surface that owns its distance (Hermite data), so
// dual contouring reproduces sharp edges. Changed bricks are re-meshed and appended to a binary
// stream (meshStream); the final part is written directly as OpenUSD (resultFile).
#define FMI2_IMPLEMENT
#include "fmi2_model.h"
#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <thread>
#include <unordered_map>

const char* const fmi2x::GUID = CNC_GUID;
struct V { double x = 0, y = 0, z = 0; };
static V operator+(V a, V b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
static V operator-(V a, V b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
static V operator*(V a, double s) { return {a.x * s, a.y * s, a.z * s}; }
static double dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static V norm(V a) { double l = sqrt(dot(a, a)); return l > 1e-12 ? a * (1 / l) : V{0, 0, 1}; }
struct Oct { int16_t u = 0, v = 0; };
static Oct enc(V n) { double s = fabs(n.x) + fabs(n.y) + fabs(n.z), x = n.x / s, y = n.y / s; if (n.z < 0) { double a = (1 - fabs(y)) * (x >= 0 ? 1 : -1), b = (1 - fabs(x)) * (y >= 0 ? 1 : -1); x = a; y = b; } return {(int16_t)lround(x * 32767), (int16_t)lround(y * 32767)}; }
static V dec(Oct o) { double x = o.u / 32767., y = o.v / 32767., z = 1 - fabs(x) - fabs(y); if (z < 0) { double a = (1 - fabs(y)) * (x >= 0 ? 1 : -1), b = (1 - fabs(x)) * (y >= 0 ? 1 : -1); x = a; y = b; } return norm({x, y, z}); }

struct MeshOut { std::vector<float> p, n; std::vector<int> q; };

struct Milling : fmi2x::Model {
    // parameters
    double h = 0.4, lo[3] = {0, 0, -20}, hi[3] = {100, 100, 0}, kc11 = 1800, mc = 0.25, holderR = 22, eff = 0.8, pMax = 7.5; int shape = 0;
    std::string stockFile, meshStream, resultFile; double pointAngle0 = 180;
    // inputs
    double x = 0, y = 0, z = 250, ax = 0, ay = 0, az = 1, R = 5, R2 = 0, tip = 180, cutLen = 30, gauge = 110, rpm = 0; int flutes = 4, meshTrigger = 0, enable = 1;
    // outputs
    double removed = 0, remaining = 0, stockVol = 0, mrr = 0, power = 0, torque = 0, force = 0, load = 0, ae = 0; int collision = 0, collisions = 0, rapidCut = 0, frames = 0, cutting = 0; int rapidIn = 0;

    int nx = 0, ny = 0, nz = 0; double o[3]{}; std::vector<float> d; std::vector<Oct> nr;
    static constexpr int B = 16; int bx = 0, by = 0, bz = 0; std::vector<uint8_t> dirty; V last{0, 0, 250}, axis{0, 0, 1}; int lastTrig = 0; std::ofstream st; unsigned nt = 1;

    Milling() {
        R_("voxelSize", &h, "parameter", "mm", "Grid spacing of the distance field");
        const char* a[] = {"X", "Y", "Z"}; static std::string s[6]; for (int i = 0; i < 3; i++) { s[i] = std::string("stockMin") + a[i]; s[i + 3] = std::string("stockMax") + a[i]; R_(s[i].c_str(), &lo[i], "parameter", "mm", "Stock bounds in workpiece coordinates"); R_(s[i + 3].c_str(), &hi[i], "parameter", "mm", "Stock bounds in workpiece coordinates"); }
        R_("specificCuttingForce", &kc11, "parameter", "N/mm2", "Kienzle kc1.1 of the material (1800: C45 steel, 700: aluminium)"); R_("kienzleExponent", &mc, "parameter", "", "Kienzle exponent mc"); R_("holderRadius", &holderR, "parameter", "mm", "Tool holder radius for collision detection");
        R_("driveEfficiency", &eff, "parameter", "", "Spindle drive efficiency"); R_("spindlePower", &pMax, "parameter", "kW", "Rated spindle power (data sheet 7.5)");
        I("stockShape", &shape, "parameter", "0 cuboid, 1 cylinder (axis Z), 2 distance field from stockFile"); S("stockFile", &stockFile, "parameter", "Distance field file (.sdf) for arbitrary workpieces"); S("meshStream", &meshStream, "parameter", "Output: binary stream of changed surface bricks"); S("resultFile", &resultFile, "parameter", "Output: final workpiece as OpenUSD (.usda)");
        R_("x", &x, "input", "mm", "Tool tip in workpiece coordinates"); R_("y", &y, "input", "mm", "Tool tip"); R_("z", &z, "input", "mm", "Tool tip"); R_("axisX", &ax, "input", "", "Tool axis, tip to spindle"); R_("axisY", &ay, "input", "", "Tool axis"); R_("axisZ", &az, "input", "", "Tool axis");
        R_("toolRadius", &R, "input", "mm", "Cutter radius"); R_("toolCornerRadius", &R2, "input", "mm", "Corner radius (R2 = R: ball nose)"); R_("toolPointAngle", &tip, "input", "deg", "Point angle, 180 = flat, 118 = twist drill"); R_("cuttingLength", &cutLen, "input", "mm", "Usable flute length"); R_("toolLength", &gauge, "input", "mm", "Gauge length; the holder starts 60 % up"); R_("spindleSpeed", &rpm, "input", "1/min", "Spindle speed");
        I("flutes", &flutes, "input", "Number of cutting edges"); I("meshTrigger", &meshTrigger, "input", "Write changed bricks to meshStream whenever this value changes"); B_("enable", &enable, "input", "Material removal enabled"); B_("rapid", &rapidIn, "input", "Rapid traverse active");
        R_("removedVolume", &removed, "output", "mm3", "Removed material"); R_("remainingVolume", &remaining, "output", "mm3", "Current workpiece volume"); R_("stockVolume", &stockVol, "output", "mm3", "Initial workpiece volume"); R_("removalRate", &mrr, "output", "cm3/min", "Material removal rate"); R_("cuttingForce", &force, "output", "N", "Mean tangential force (Kienzle)"); R_("torque", &torque, "output", "N.m", "Spindle torque"); R_("power", &power, "output", "kW", "Spindle motor power"); R_("spindleLoad", &load, "output", "%", "Power relative to rated power");
        I("collisionCount", &collisions, "output", "Steps with holder or stationary-spindle contact"); I("framesWritten", &frames, "output", "Frames in meshStream"); B_("collision", &collision, "output", "Holder, shank or stationary tool touches the workpiece"); B_("rapidInMaterial", &rapidCut, "output", "Material was cut in rapid traverse"); B_("cutting", &cutting, "output", "Tool is removing material");
    }
    void R_(const char* n, double* p, const char* c, const char* u, const char* q) { Model::R(n, p, c, u, q); }
    void B_(const char* n, int* p, const char* c, const char* q) { Model::B(n, p, c, q); }

    size_t id(int i, int j, int k) const { return ((size_t)k * ny + j) * nx + i; }
    V pos(int i, int j, int k) const { return {o[0] + i * h, o[1] + j * h, o[2] + k * h}; }
    static double occ(float v, double h) { return std::clamp(0.5 - v / h, 0., 1.); }
    template <class F> void par(int a, int b, F f) { int n = std::min<int>(nt, b - a); if (n < 2) { for (int i = a; i < b; i++) f(i); return; } std::atomic<int> c{a}; std::vector<std::thread> t; for (int w = 0; w < n; w++) t.emplace_back([&] { for (int i; (i = c++) < b;) f(i); }); for (auto& q : t) q.join(); }

    void init() override {
        nt = std::clamp(std::thread::hardware_concurrency(), 1u, 12u);
        if (h <= 0) throw std::runtime_error("voxelSize must be positive");
        std::vector<float> f; int fn[3]; float fh, fo[3];
        if (shape == 2) { std::ifstream in(stockFile, std::ios::binary); char mg[4]; if (!in.read(mg, 4) || memcmp(mg, "SDF1", 4)) throw std::runtime_error("cannot read stock distance field " + stockFile); in.read((char*)fn, 12); in.read((char*)&fh, 4); in.read((char*)fo, 12);
            size_t n = (size_t)fn[0] * fn[1] * fn[2]; if (n > 400000000) throw std::runtime_error("stock distance field too large"); f.resize(n); if (!in.read((char*)f.data(), n * 4)) throw std::runtime_error("truncated stock distance field"); h = fh; nx = fn[0]; ny = fn[1]; nz = fn[2]; for (int i = 0; i < 3; i++) { o[i] = fo[i]; lo[i] = o[i] + 2 * h; hi[i] = o[i] + (fn[i] - 3) * h; } }
        else { int n[3]; for (int i = 0; i < 3; i++) { double e = hi[i] - lo[i]; if (e <= 0) throw std::runtime_error("empty stock"); n[i] = (int)ceil(e / h - 1e-9) + 5; o[i] = lo[i] - 2.37 * h; } nx = n[0] + 1; ny = n[1] + 1; nz = n[2] + 1; } // offset keeps faces off the nodes
        size_t N = (size_t)nx * ny * nz; if (N > 400000000) throw std::runtime_error("voxelSize too small for this stock"); d.resize(N); nr.resize(N);
        V c{(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2}, e{(hi[0] - lo[0]) / 2, (hi[1] - lo[1]) / 2, (hi[2] - lo[2]) / 2}; std::vector<double> vol(nz);
        par(0, nz, [&](int k) { double s = 0; for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) { V p = pos(i, j, k) - c, n; double v; size_t q = id(i, j, k);
            if (shape == 2) { v = f[q]; auto g = [&](int a, int b, int t) { return (double)f[id(std::clamp(a, 0, nx - 1), std::clamp(b, 0, ny - 1), std::clamp(t, 0, nz - 1))]; }; n = norm({g(i + 1, j, k) - g(i - 1, j, k), g(i, j + 1, k) - g(i, j - 1, k), g(i, j, k + 1) - g(i, j, k - 1)}); }
            else { double qz = fabs(p.z) - e.z; if (shape == 1) { double r = hypot(p.x, p.y), qr = r - std::min(e.x, e.y); n = qr > qz ? V{p.x / std::max(r, 1e-9), p.y / std::max(r, 1e-9), 0} : V{0, 0, p.z < 0 ? -1. : 1.}; v = std::max(qr, qz); }
                else { double qx = fabs(p.x) - e.x, qy = fabs(p.y) - e.y; v = std::max({qx, qy, qz}); n = v == qz ? V{0, 0, p.z < 0 ? -1. : 1.} : v == qx ? V{p.x < 0 ? -1. : 1., 0, 0} : V{0, p.y < 0 ? -1. : 1., 0}; } }
            d[q] = (float)v; nr[q] = enc(n); s += occ(d[q], h); } vol[k] = s; });
        for (double v : vol) stockVol += v; stockVol *= h * h * h; remaining = stockVol;
        bx = (nx + B - 1) / B; by = (ny + B - 1) / B; bz = (nz + B - 1) / B; dirty.assign((size_t)bx * by * bz, 1); last = {x, y, z}; axis = norm({ax, ay, az}); lastTrig = meshTrigger;
        if (!meshStream.empty()) { st.open(meshStream, std::ios::binary); if (!st) throw std::runtime_error("cannot write " + meshStream); st.write("CNCM", 4); int hd[4] = {1, bx, by, bz}; st.write((char*)hd, 16); float q[4] = {(float)h, (float)o[0], (float)o[1], (float)o[2]}; st.write((char*)q, 16); writeFrame(0); }
    }
    // signed distance and outward normal (radial, axial) of the cutter, tip at r=0, s=0
    struct Prof { double R, r2, H, cs, sn; };
    static double prof(const Prof& t, double r, double s, double& nr_, double& ns_) {
        double top = s - t.H, R = t.R; double v;
        if (t.cs > 0) { // conical point: half-spaces side, cone, top
            double side = r - R, cone = r * t.cs - s * t.sn; v = side; nr_ = 1; ns_ = 0; if (cone > v) { v = cone; nr_ = t.cs; ns_ = -t.sn; } if (top > v) { v = top; nr_ = 0; ns_ = 1; } return v; }
        double a = r - (R - t.r2), b = t.r2 - s; // corner circle centred at (R-r2, r2)
        if (a > 0 && b > 0) { double l = hypot(a, b); v = l - t.r2; nr_ = a / std::max(l, 1e-9); ns_ = -b / std::max(l, 1e-9); }
        else if (a - 0 > b) { v = a - t.r2; nr_ = 1; ns_ = 0; } else { v = b - t.r2; nr_ = 0; ns_ = -1; }
        if (top > v) { v = top; nr_ = 0; ns_ = 1; } return v; }
    // min over the sweep; returns distance and normal
    static double sweep(const Prof& t, V p, V a, V ab, V w, V& n) {
        auto at = [&](double u, V* nn) { V q = p - a - ab * u; double s = dot(q, w); V rr = q - w * s; double r = sqrt(dot(rr, rr)), n1, n2; double v = prof(t, r, s, n1, n2); if (nn) *nn = norm((r > 1e-9 ? rr * (1 / r) : V{1, 0, 0}) * n1 + w * n2); return v; };
        double L2 = dot(ab, ab); if (L2 < 1e-14) return at(0, &n); double u;
        double along = dot(ab, w); if (along * along < 1e-14 * L2 + 1e-18) u = std::clamp(dot(p - a, ab) / L2, 0., 1.); // motion square to the axis: closed form
        else if (along * along > L2 * (1 - 1e-12)) { Prof q = t; q.H += fabs(along); V lo = along < 0 ? a + ab : a, r = p - lo; double s = dot(r, w); V rr = r - w * s; double l = sqrt(dot(rr, rr)), n1, n2, v = prof(q, l, s, n1, n2); n = norm((l > 1e-9 ? rr * (1 / l) : V{1, 0, 0}) * n1 + w * n2); return v; } // plunge / retract: a longer tool
        else { const double g = 0.6180339887498949; double l = 0, r = 1, c = r - g, e = g, fc = at(c, nullptr), fe = at(e, nullptr); for (int i = 0; i < 18; i++) { if (fc < fe) { r = e; e = c; fe = fc; c = r - g * (r - l); fc = at(c, nullptr); } else { l = c; c = e; fc = fe; e = l + g * (r - l); fe = at(e, nullptr); } } u = (l + r) / 2; double fu = at(u, nullptr), f0 = at(0, nullptr), f1 = at(1, nullptr); if (f0 <= fu) { u = 0; fu = f0; } if (f1 < fu) u = 1; }
        return at(u, &n); }

    bool range(V a, V b, V w, double R, double H, int r[6]) const { double A[3] = {a.x, a.y, a.z}, C[3] = {b.x, b.y, b.z}, W[3] = {w.x, w.y, w.z}; int N[3] = {nx, ny, nz};
        for (int i = 0; i < 3; i++) { double rr = R * sqrt(std::max(0., 1 - W[i] * W[i])), l = std::min(A[i], C[i]) + std::min(0., W[i] * H) - rr - 3 * h, u = std::max(A[i], C[i]) + std::max(0., W[i] * H) + rr + 3 * h; r[2 * i] = std::max(0, (int)floor((l - o[i]) / h)); r[2 * i + 1] = std::min(N[i] - 1, (int)ceil((u - o[i]) / h)); if (r[2 * i] > r[2 * i + 1]) return false; } return true; }

    void step(double, double dt) override {
        V p{x, y, z}, w = norm({ax, ay, az}); collision = rapidCut = cutting = 0; double cut = 0; bool active = enable && R > 0;
        if (active) { V a = last, ab = p - a; double L = sqrt(dot(ab, ab)); if (fabs(dot(w, axis) - 1) > 1e-9) { a = p; ab = V{}; L = 0; } // axis re-orientation is not swept
            double half = tip > 0 && tip < 179.9 ? tip * 3.14159265358979 / 360 : 0; Prof t{R, std::clamp(R2, 0., R), std::max(cutLen, R), half > 0 ? cos(half) : 0, half > 0 ? sin(half) : 1}; int r[6];
            if (L > 1e-9 && range(a, p, w, R, t.H, r)) { int K = r[5] - r[4] + 1; std::vector<double> dv(K, 0.);
                auto slab = [&](int kk) { int k = r[4] + kk; double s = 0; for (int j = r[2]; j <= r[3]; j++) for (int i = r[0]; i <= r[1]; i++) { size_t q = id(i, j, k); float old = d[q]; if (old > 3 * h) continue; V n; double v = -sweep(t, pos(i, j, k), a, ab, w, n); if (v > old) { s += occ(old, h) - occ((float)v, h); d[q] = (float)v; nr[q] = enc(n * -1.); if (v > -2 * h) mark(i, j, k); } } dv[kk] = s; };
                size_t cells = (size_t)(r[1] - r[0] + 1) * (r[3] - r[2] + 1) * K; if (cells > 60000 && nt > 1) par(0, K, slab); else for (int kk = 0; kk < K; kk++) slab(kk);
                for (double s : dv) cut += s; cut *= h * h * h; }
            // holder / shank above the flutes: sample the stock field instead of cutting
            if (last.x != p.x || last.y != p.y || last.z != p.z) { double hs = std::max(t.H, gauge * 0.6); for (double s = t.H + h; s < t.H + 60 && !collision; s += 2) { double rr = s >= hs ? holderR : R; V c = p + w * s; V u = norm(fabs(w.z) < .9 ? V{-w.y, w.x, 0} : V{1, 0, 0}); u = norm(u - w * dot(u, w)); V v{w.y * u.z - w.z * u.y, w.z * u.x - w.x * u.z, w.x * u.y - w.y * u.x}; for (int a = 0; a < 16; a++) { double f = a * 3.14159265 / 8; if (sample(c + u * (rr * cos(f)) + v * (rr * sin(f))) < -h) { collision = 1; break; } } } } }
        double eps = 1e-6; cutting = cut > eps; if (cutting && rpm < 1) collision = 1; if (cutting && rapidIn && cut > 0.25 * h * R) rapidCut = 1; collisions += collision;
        removed += cut; remaining = stockVol - removed; mrr = dt > 0 ? cut / dt * 60 / 1000 : 0; // cm3/min
        V ab = p - last; double feed = dt > 0 ? sqrt(dot(ab, ab)) / dt * 60 : 0; power = torque = force = load = 0;
        if (cutting && rpm > 1 && feed > 0) { double fz = feed / (rpm * std::max(1, flutes)), hm = std::clamp(fz * 0.6, 0.005, 1.0), kc = kc11 * pow(hm, -mc); power = mrr * kc / (60000 * eff) ; torque = power * eff * 9549 / rpm; force = torque * 1000 / R; load = power / pMax * 100; }
        last = p; axis = w; if (meshTrigger != lastTrig) { lastTrig = meshTrigger; if (st.is_open()) writeFrame(meshTrigger); }
    }
    double sample(V p) const { double f[3] = {(p.x - o[0]) / h, (p.y - o[1]) / h, (p.z - o[2]) / h}; int N[3] = {nx, ny, nz}, i[3]; for (int a = 0; a < 3; a++) { i[a] = (int)floor(f[a]); if (i[a] < 0 || i[a] >= N[a] - 1) return 1e9; f[a] -= i[a]; } double s = 0; for (int c = 0; c < 8; c++) s += d[id(i[0] + (c & 1), i[1] + (c >> 1 & 1), i[2] + (c >> 2))] * ((c & 1) ? f[0] : 1 - f[0]) * ((c >> 1 & 1) ? f[1] : 1 - f[1]) * ((c >> 2) ? f[2] : 1 - f[2]); return s; }
    void mark(int i, int j, int k) { for (int c = 0; c < 8; c++) { int a = std::min((i + ((c & 1) ? 1 : -2)) < 0 ? 0 : (i + ((c & 1) ? 1 : -2)) / B, bx - 1), b = std::min((j + ((c >> 1 & 1) ? 1 : -2)) < 0 ? 0 : (j + ((c >> 1 & 1) ? 1 : -2)) / B, by - 1), e = std::min((k + ((c >> 2) ? 1 : -2)) < 0 ? 0 : (k + ((c >> 2) ? 1 : -2)) / B, bz - 1); dirty[((size_t)e * by + b) * bx + a] = 1; } }

    // ------------------------------------------------------------------ dual contouring
    struct Hit { V p, n; };
    bool hit(int i, int j, int k, int a, Hit& r, bool& flip) const { // surface crossing on the edge from node (i,j,k) along axis a
        int i2 = i + (a == 0), j2 = j + (a == 1), k2 = k + (a == 2); if (i2 >= nx || j2 >= ny || k2 >= nz) return false; size_t q0 = id(i, j, k), q1 = id(i2, j2, k2); double v0 = d[q0], v1 = d[q1]; if ((v0 < 0) == (v1 < 0)) return false; flip = v0 < 0; // material on the low side
        size_t out = flip ? q1 : q0, in = flip ? q0 : q1; double vo = flip ? v1 : v0, vi = flip ? v0 : v1; V no = dec(nr[out]), ni = dec(nr[in]); auto comp = [a](V n) { return a == 0 ? n.x : a == 1 ? n.y : n.z; }; double sgn = flip ? 1 : -1, t = -1; V n = no; // t: from inside node to outside node
        double co = comp(no) * sgn, ci = comp(ni) * sgn; if (co > 0.05) { double u = 1 - vo / (co * h); if (u >= -1e-3 && u <= 1 + 1e-3) { t = u; n = no; } } if (t < -0.5 && ci > 0.05) { double u = -vi / (ci * h); if (u >= -1e-3 && u <= 1 + 1e-3) { t = u; n = ni; } }
        if (t < -0.5) { t = vi / (vi - vo); n = fabs(vo) < fabs(vi) ? no : ni; } t = std::clamp(t, 0., 1.); V p = pos(i, j, k); double off = (flip ? t : 1 - t) * h; if (a == 0) p.x += off; else if (a == 1) p.y += off; else p.z += off; r = {p, n}; return true; }
    bool vertex(int i, int j, int k, V& out) const { // cell with lowest node (i,j,k)
        Hit H[12]; int n = 0; bool f; for (int c = 0; c < 4; c++) { int a = c & 1, b = c >> 1; if (hit(i, j + a, k + b, 0, H[n], f)) n++; if (hit(i + a, j, k + b, 1, H[n], f)) n++; if (hit(i + a, j + b, k, 2, H[n], f)) n++; } if (!n) return false;
        V m; for (int c = 0; c < n; c++) m = m + H[c].p; m = m * (1. / n); double A[6] = {0}, b[3] = {0}; for (int c = 0; c < n; c++) { V q = H[c].n; double e = dot(q, H[c].p - m); A[0] += q.x * q.x; A[1] += q.x * q.y; A[2] += q.x * q.z; A[3] += q.y * q.y; A[4] += q.y * q.z; A[5] += q.z * q.z; b[0] += q.x * e; b[1] += q.y * e; b[2] += q.z * e; }
        double l = 0.02 * n; A[0] += l; A[3] += l; A[5] += l; // regularised towards the mass point
        double c0 = A[3] * A[5] - A[4] * A[4], c1 = A[2] * A[4] - A[1] * A[5], c2 = A[1] * A[4] - A[2] * A[3], D = A[0] * c0 + A[1] * c1 + A[2] * c2; V s{(c0 * b[0] + c1 * b[1] + c2 * b[2]) / D, (c1 * b[0] + (A[0] * A[5] - A[2] * A[2]) * b[1] + (A[1] * A[2] - A[0] * A[4]) * b[2]) / D, (c2 * b[0] + (A[1] * A[2] - A[0] * A[4]) * b[1] + (A[0] * A[3] - A[1] * A[1]) * b[2]) / D};
        V p = m + s, c = pos(i, j, k); p.x = std::clamp(p.x, c.x, c.x + h); p.y = std::clamp(p.y, c.y, c.y + h); p.z = std::clamp(p.z, c.z, c.z + h); out = p; return true; }
    // mesh of all edges owned by nodes in [a,b); smooth = split vertices at creases and add normals
    void mesh(const int a[3], const int b[3], MeshOut& out, bool smooth) const {
        int w[3] = {b[0] - a[0] + 1, b[1] - a[1] + 1, b[2] - a[2] + 1}; std::vector<int> vi((size_t)w[0] * w[1] * w[2], -2); std::vector<V> P; auto cell = [&](int i, int j, int k) { size_t q = ((size_t)(k - a[2] + 1) * w[1] + (j - a[1] + 1)) * w[0] + (i - a[0] + 1); if (vi[q] == -2) { V p; if (i < 0 || j < 0 || k < 0 || !vertex(i, j, k, p)) vi[q] = -1; else { vi[q] = (int)P.size(); P.push_back(p); } } return vi[q]; };
        struct Quad { int v[4]; V n; }; std::vector<Quad> Q; Hit H; bool f;
        for (int k = a[2]; k < b[2]; k++) for (int j = a[1]; j < b[1]; j++) for (int i = a[0]; i < b[0]; i++) for (int x = 0; x < 3; x++) if (hit(i, j, k, x, H, f)) { int c[4]; if (x == 0) { c[0] = cell(i, j - 1, k - 1); c[1] = cell(i, j, k - 1); c[2] = cell(i, j, k); c[3] = cell(i, j - 1, k); } else if (x == 1) { c[0] = cell(i - 1, j, k - 1); c[1] = cell(i - 1, j, k); c[2] = cell(i, j, k); c[3] = cell(i, j, k - 1); } else { c[0] = cell(i - 1, j - 1, k); c[1] = cell(i, j - 1, k); c[2] = cell(i, j, k); c[3] = cell(i - 1, j, k); }
            if (c[0] < 0 || c[1] < 0 || c[2] < 0 || c[3] < 0) continue; if (!f) std::swap(c[1], c[3]); Q.push_back({{c[0], c[1], c[2], c[3]}, H.n}); }
        auto add = [&](V p, V n) { out.p.insert(out.p.end(), {(float)p.x, (float)p.y, (float)p.z}); if (smooth) out.n.insert(out.n.end(), {(float)n.x, (float)n.y, (float)n.z}); return (int)(out.p.size() / 3) - 1; };
        if (!smooth) { for (V p : P) add(p, {}); for (auto& q : Q) for (int c : q.v) out.q.push_back(c); return; }
        std::vector<std::vector<int>> inc(P.size()); for (int q = 0; q < (int)Q.size(); q++) for (int c : Q[q].v) inc[c].push_back(q); out.q.assign(Q.size() * 4, -1);
        for (int v = 0; v < (int)P.size(); v++) { std::vector<std::pair<V, int>> g; for (int q : inc[v]) { int hitg = -1; for (int e = 0; e < (int)g.size(); e++) if (dot(norm(g[e].first), Q[q].n) > 0.82) { hitg = e; g[e].first = g[e].first + Q[q].n; break; } if (hitg < 0) { hitg = (int)g.size(); g.push_back({Q[q].n, 0}); } for (int c = 0; c < 4; c++) if (Q[q].v[c] == v) out.q[q * 4 + c] = -2 - hitg; }
            for (auto& e : g) e.second = add(P[v], norm(e.first)); for (int q : inc[v]) for (int c = 0; c < 4; c++) if (Q[q].v[c] == v) out.q[q * 4 + c] = g[-2 - out.q[q * 4 + c]].second; }
    }
    void writeFrame(int tag) {
        std::vector<int> L; for (int i = 0; i < (int)dirty.size(); i++) if (dirty[i]) { L.push_back(i); dirty[i] = 0; } std::vector<MeshOut> R(L.size());
        par(0, (int)L.size(), [&](int c) { int q = L[c], a[3] = {q % bx * B, q / bx % by * B, q / bx / by * B}, b[3] = {std::min(a[0] + B, nx), std::min(a[1] + B, ny), std::min(a[2] + B, nz)}; mesh(a, b, R[c], true); });
        int hd[2] = {tag, (int)L.size()}; st.write((char*)hd, 8); for (size_t c = 0; c < L.size(); c++) { int r[3] = {L[c], (int)(R[c].p.size() / 3), (int)(R[c].q.size() / 4)}; st.write((char*)r, 12); st.write((char*)R[c].p.data(), R[c].p.size() * 4); st.write((char*)R[c].n.data(), R[c].n.size() * 4); st.write((char*)R[c].q.data(), R[c].q.size() * 4); } st.flush(); frames++; }
    void terminate() override {
        if (st.is_open()) st.close(); if (resultFile.empty()) return; MeshOut m; int a[3] = {0, 0, 0}, b[3] = {nx, ny, nz}; mesh(a, b, m, false); FILE* f = fopen(resultFile.c_str(), "wb"); if (!f) throw std::runtime_error("cannot write " + resultFile); size_t np = m.p.size() / 3, nq = m.q.size() / 4; float e[6] = {1e9f, 1e9f, 1e9f, -1e9f, -1e9f, -1e9f}; for (size_t i = 0; i < m.p.size(); i++) { e[i % 3] = std::min(e[i % 3], m.p[i] / 1000); e[3 + i % 3] = std::max(e[3 + i % 3], m.p[i] / 1000); }
        fprintf(f, "#usda 1.0\n(\n    defaultPrim = \"Workpiece\"\n    metersPerUnit = 1\n    upAxis = \"Z\"\n)\n\ndef Xform \"Workpiece\" (kind = \"component\")\n{\n    custom double cnc:removedVolume_mm3 = %.3f\n    custom double cnc:remainingVolume_mm3 = %.3f\n    custom double cnc:voxelSize_mm = %g\n    def Mesh \"Geometry\"\n    {\n        uniform token subdivisionScheme = \"none\"\n        float3[] extent = [(%g, %g, %g), (%g, %g, %g)]\n        point3f[] points = [", removed, remaining, h, e[0], e[1], e[2], e[3], e[4], e[5]);
        for (size_t i = 0; i < np; i++) fprintf(f, "%s(%.7g, %.7g, %.7g)", i ? ", " : "", m.p[3 * i] / 1000, m.p[3 * i + 1] / 1000, m.p[3 * i + 2] / 1000); fprintf(f, "]\n        int[] faceVertexCounts = ["); for (size_t i = 0; i < nq; i++) fprintf(f, i ? ", 4" : "4"); fprintf(f, "]\n        int[] faceVertexIndices = ["); for (size_t i = 0; i < m.q.size(); i++) fprintf(f, "%s%d", i ? ", " : "", m.q[i]); fprintf(f, "]\n    }\n}\n"); fclose(f); }
};
fmi2x::Model* fmi2x::create() { return new Milling; }
