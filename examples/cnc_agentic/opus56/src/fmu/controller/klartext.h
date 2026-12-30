// HEIDENHAIN Klartext (iTNC 530) interpreter -> compensated tool-centre path.
// Units: mm, mm/min in the program; segments carry mm and mm/s. Tool axis Z, plane XY.
//
// Supported: BLK FORM 0.1/0.2, TOOL DEF, TOOL CALL (S F DL DR), L/LP, CC, C/CP, CR, CT, RND, CHF,
//   APPR/DEP LT LN CT LCT, R0/RL/RR, FK subset (FC/FCT with known circle + FLT/FL tangents),
//   CYCL DEF 200/201 + CYCL CALL/M99, CYCL DEF 7 (datum shift) and 10 (rotation), 9 (dwell),
//   LBL / CALL LBL [REP], FN 0-13, Q formulas, M0-M9, M13, M30, M99.
// Anything else raises an error with the source line - never a silent skip.
#pragma once
#include <algorithm>
#include <cctype>
#include <cmath>
#include <fstream>
#include <map>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

namespace kt {
constexpr double PI = 3.14159265358979323846, DEG = PI / 180, EPS = 1e-6;
struct P2 { double x = 0, y = 0; };
inline P2 operator+(P2 a, P2 b) { return {a.x + b.x, a.y + b.y}; }
inline P2 operator-(P2 a, P2 b) { return {a.x - b.x, a.y - b.y}; }
inline P2 operator*(P2 a, double s) { return {a.x * s, a.y * s}; }
inline double dot(P2 a, P2 b) { return a.x * b.x + a.y * b.y; }
inline double crs(P2 a, P2 b) { return a.x * b.y - a.y * b.x; }
inline double len(P2 a) { return std::hypot(a.x, a.y); }
inline P2 unit(P2 a) { double l = len(a); return l > 0 ? a * (1 / l) : P2{1, 0}; }
inline P2 left(P2 a) { return {-a.y, a.x}; }
inline P2 pol(double a) { return {cos(a), sin(a)}; }
inline double ang(P2 a) { return atan2(a.y, a.x); }
inline P2 rot(P2 a, double t) { double c = cos(t), s = sin(t); return {c * a.x - s * a.y, s * a.x + c * a.y}; }

struct Tool { double L = 0, R = 0, R2 = 0; };
struct State { double feed = 0; bool rapid = false, spindle = false, coolant = false; double S = 0; int tool = 0, line = 0; double toolR = 0, toolL = 0; };
enum Kind { MOVE, DWELL, TOOLCHANGE };
// arc: centre c, start angle a0, signed sweep (ccw +), z interpolated linearly (helix)
struct Seg { Kind kind = MOVE; bool arc = false; P2 a, b, c; double za = 0, zb = 0, R = 0, a0 = 0, sweep = 0, dwell = 0; State st;
    double length() const { double h = arc ? std::fabs(sweep) * R : len(b - a); return std::hypot(h, zb - za); }
    void at(double u, double& x, double& y, double& z) const {
        P2 p = arc ? c + pol(a0 + sweep * u) * R : a + (b - a) * u; x = p.x; y = p.y; z = za + (zb - za) * u; }
    void dir(double u, double d[3]) const { double L = length(); if (L < 1e-12) { d[0] = d[1] = d[2] = 0; return; }
        P2 t = arc ? left(pol(a0 + sweep * u)) * (sweep * R) : b - a; d[0] = t.x / L; d[1] = t.y / L; d[2] = (zb - za) / L; }
};

class Interpreter {
public:
    std::vector<Seg> path; std::map<int, Tool> tools; std::map<int, double> Q;
    double bmin[3] = {0, 0, -20}, bmax[3] = {100, 100, 0};
    double toolChangeTime = 6; std::string name;
    std::vector<std::string> source;

    void load(const std::string& file) {
        std::ifstream f(file); if (!f) throw std::runtime_error("cannot open program " + file);
        std::string s; while (std::getline(f, s)) source.push_back(s);
        parseBlocks(); run();
    }

private:
    struct Block { int line; std::string text; std::vector<std::string> w; std::map<int, double> q; std::vector<std::string> qraw; };
    struct El { enum T { LINE, ARC, RND, CHF, APPR, DEP, FC, FLT } t = LINE; P2 a, b, c; double za = 0, zb = 0, R = 0, sweep = 0; State st;
        std::string mode; double len = 0, cca = 0; bool known = false, closed = false, hasEnd = false; };
    std::vector<Block> blk; std::map<std::string, size_t> lbl;
    std::vector<El> buf; State st; int comp = 0, bufComp = 0;
    P2 prog, act; double pz = 0, az = 0; P2 cc; P2 lastDir{1, 0};
    P2 shift; double shz = 0, rotA = 0;
    int cyc = 0; std::map<int, double> cq; bool started = false;
    P2 fkStart; bool inFk = false; int curLine = 0;

    [[noreturn]] void err(const std::string& m) const { throw std::runtime_error("line " + std::to_string(curLine) + ": " + m + (curLine > 0 && curLine <= (int)source.size() ? "  [" + source[curLine - 1] + "]" : "")); }

    // ---------------------------------------------------------------- parsing
    static bool isQLine(const std::string& s) { size_t i = 0; while (i < s.size() && isspace((unsigned char)s[i])) i++;
        if (i >= s.size() || s[i] != 'Q') return false; size_t j = i + 1; while (j < s.size() && isdigit((unsigned char)s[j])) j++;
        return j > i + 1; }
    void parseBlocks() {
        for (int n = 1; n <= (int)source.size(); n++) {
            std::string s = source[n - 1]; size_t k = s.find(';'); if (k != std::string::npos) s = s.substr(0, k);
            for (char& c : s) { c = (char)toupper((unsigned char)c); if (c == ',') c = '.'; if (c == '~' || c == '\t' || c == '\r') c = ' '; }
            size_t i = s.find_first_not_of(' '); if (i == std::string::npos) continue; s = s.substr(i);
            // a cycle's Q lines are continuations: they carry no block number
            if (isQLine(s) && !blk.empty() && blk.back().text.rfind("CYCL DEF", 0) == 0) { blk.back().qraw.push_back(s); continue; }
            size_t j = 0; while (j < s.size() && isdigit((unsigned char)s[j])) j++;
            if (j && (j == s.size() || s[j] == ' ')) s = s.substr(j);
            i = s.find_first_not_of(' '); if (i == std::string::npos) continue; s = s.substr(i);
            while (!s.empty() && s.back() == ' ') s.pop_back();
            Block b; b.line = n; b.text = s; std::istringstream is(s); std::string w; while (is >> w) b.w.push_back(w);
            if (b.w[0] == "LBL" && b.w.size() > 1 && b.w[1] != "0") lbl[b.w[1]] = blk.size();
            blk.push_back(b);
        }
    }
    // expression: + - * / ^ ( ) functions, Q parameters
    struct Ex { const std::string& s; size_t i; const std::map<int, double>& Q; };
    static void ws(Ex& e) { while (e.i < e.s.size() && e.s[e.i] == ' ') e.i++; }
    double prim(Ex& e) const {
        ws(e); if (e.i >= e.s.size()) err("number expected"); char c = e.s[e.i];
        if (c == '+') { e.i++; return prim(e); } if (c == '-') { e.i++; return -prim(e); }
        if (c == '(') { e.i++; double v = expr(e); ws(e); if (e.i >= e.s.size() || e.s[e.i] != ')') err("')' expected"); e.i++; return v; }
        if (c == 'Q' && e.i + 1 < e.s.size() && isdigit((unsigned char)e.s[e.i + 1])) { e.i++; int n = 0; while (e.i < e.s.size() && isdigit((unsigned char)e.s[e.i])) n = n * 10 + (e.s[e.i++] - '0');
            auto it = e.Q.find(n); return it == e.Q.end() ? 0.0 : it->second; }
        if (isdigit((unsigned char)c) || c == '.') { size_t j = e.i; while (j < e.s.size() && (isdigit((unsigned char)e.s[j]) || e.s[j] == '.')) j++;
            double v = strtod(e.s.substr(e.i, j - e.i).c_str(), nullptr); e.i = j; return v; }
        std::string f; while (e.i < e.s.size() && isalpha((unsigned char)e.s[e.i])) f += e.s[e.i++];
        if (f == "PI") return PI; double v = f.empty() ? 0 : prim(e);
        if (f == "SIN") return sin(v * DEG); if (f == "COS") return cos(v * DEG); if (f == "TAN") return tan(v * DEG);
        if (f == "SQRT") return sqrt(v); if (f == "SQ") return v * v; if (f == "ABS") return fabs(v); if (f == "INT") return trunc(v);
        if (f == "NEG") return -v; if (f == "LN") return log(v); if (f == "EXP") return exp(v);
        if (f == "ASIN") return asin(v) / DEG; if (f == "ACOS") return acos(v) / DEG; if (f == "ATAN") return atan(v) / DEG;
        err("cannot evaluate expression '" + e.s + "'");
    }
    double pw(Ex& e) const { double v = prim(e); ws(e); if (e.i < e.s.size() && e.s[e.i] == '^') { e.i++; v = pow(v, pw(e)); } return v; }
    double term(Ex& e) const { double v = pw(e); for (;;) { ws(e); if (e.i < e.s.size() && e.s[e.i] == '*') { e.i++; v *= pw(e); } else if (e.i < e.s.size() && e.s[e.i] == '/') { e.i++; double d = pw(e); if (d == 0) err("division by zero"); v /= d; } else return v; } }
    double expr(Ex& e) const { double v = term(e); for (;;) { ws(e); if (e.i < e.s.size() && e.s[e.i] == '+') { e.i++; v += term(e); } else if (e.i < e.s.size() && e.s[e.i] == '-') { e.i++; v -= term(e); } else return v; } }
    double val(const std::string& s) const { Ex e{s, 0, Q}; double v = expr(e); ws(e); if (e.i != s.size()) err("cannot read value '" + s + "'"); return v; }

    struct Words { std::map<std::string, double> v; std::map<std::string, bool> inc; std::vector<int> m; int comp = -1; int dr = 0; bool fmax = false, hasF = false; double f = 0; std::vector<std::string> flags;
        bool has(const char* k) const { return v.count(k) > 0; } double get(const char* k, double d = 0) const { auto i = v.find(k); return i == v.end() ? d : i->second; }
        bool in(const char* k) const { auto i = inc.find(k); return i != inc.end() && i->second; } };
    Words words(const Block& b, size_t from) const {
        Words o; static const char* keys[] = {"CCX", "CCY", "CCA", "LEN", "PR", "PA", "PX", "PY", "DL", "X", "Y", "Z", "R", "S"};
        for (size_t i = from; i < b.w.size(); i++) {
            std::string t = b.w[i];
            if (t == "R0") { o.comp = 0; continue; } if (t == "RL") { o.comp = 1; continue; } if (t == "RR") { o.comp = 2; continue; }
            if (t == "FMAX") { o.fmax = true; continue; } if (t == "F" && i + 1 < b.w.size()) t += b.w[++i];
            if (t == "FMAX") { o.fmax = true; continue; } if (t == "FAUTO") continue;
            if (t == "DR+") { o.dr = 1; continue; } if (t == "DR-") { o.dr = -1; continue; }
            if (t.rfind("CLSD", 0) == 0) { o.flags.push_back(t); continue; }
            if (t[0] == 'F' && t.size() > 1) { o.f = val(t.substr(1)); o.hasF = true; continue; }
            if (t[0] == 'M' && t.size() > 1 && isdigit((unsigned char)t[1])) { o.m.push_back(atoi(t.c_str() + 1)); continue; }
            bool inc = t[0] == 'I' && t.size() > 2; std::string u = inc ? t.substr(1) : t; bool ok = false;
            if (u.rfind("DR", 0) == 0 && u.size() > 2) { o.v["DR"] = val(u.substr(2)); continue; }
            for (const char* k : keys) if (u.rfind(k, 0) == 0 && u.size() > strlen(k)) { char c = u[strlen(k)];
                if (c == '+' || c == '-' || c == '.' || c == 'Q' || isdigit((unsigned char)c)) { o.v[k] = val(u.substr(strlen(k))); o.inc[k] = inc; ok = true; break; } }
            if (!ok) err("unknown word '" + b.w[i] + "'");
        }
        return o;
    }

    // ---------------------------------------------------------------- geometry
    P2 tf(P2 p) const { return rot(p, rotA) + shift; }
    static P2 sdir(const El& e) { return e.t == El::LINE ? unit(e.b - e.a) : left(unit(e.a - e.c)) * (e.sweep > 0 ? 1. : -1.); }
    static P2 edir(const El& e) { return e.t == El::LINE ? unit(e.b - e.a) : left(unit(e.b - e.c)) * (e.sweep > 0 ? 1. : -1.); }
    static double sweepOf(P2 c, P2 a, P2 b, int dr) { double s = ang(b - c) - ang(a - c); if (dr > 0) { while (s <= 1e-9) s += 2 * PI; while (s > 2 * PI + 1e-9) s -= 2 * PI; } else { while (s >= -1e-9) s -= 2 * PI; while (s < -2 * PI - 1e-9) s += 2 * PI; } return s; }
    static bool planar(const El& e) { return e.t == El::ARC || (e.t == El::LINE && len(e.b - e.a) > 1e-7); }
    El offs(const El& e, double d) const { // shift to the left by d
        El o = e; if (e.t == El::LINE) { P2 n = left(unit(e.b - e.a)) * d; o.a = e.a + n; o.b = e.b + n; }
        else { double r = e.R - (e.sweep > 0 ? d : -d); if (r <= 1e-6) { throw std::runtime_error("line " + std::to_string(e.st.line) + ": tool radius too large for contour arc"); }
            o.R = r; o.a = e.c + (e.a - e.c) * (r / e.R); o.b = e.c + (e.b - e.c) * (r / e.R); }
        return o; }
    static bool isect(const El& p, const El& q, P2 near, P2& out) { // carriers' intersection closest to 'near'
        std::vector<P2> c;
        if (p.t == El::LINE && q.t == El::LINE) { P2 u = p.b - p.a, v = q.b - q.a; double d = crs(u, v); if (fabs(d) < 1e-12 * (1 + len(u) * len(v))) return false; c.push_back(p.a + u * (crs(q.a - p.a, v) / d)); }
        else if (p.t == El::ARC && q.t == El::ARC) { P2 d = q.c - p.c; double D = len(d); if (D < 1e-9 || D > p.R + q.R + 1e-6 || D < fabs(p.R - q.R) - 1e-6) return false;
            double a = (D * D + p.R * p.R - q.R * q.R) / (2 * D), h = sqrt(std::max(0., p.R * p.R - a * a)); P2 m = p.c + d * (a / D), n = left(d * (1 / D)) * h; c = {m + n, m - n}; }
        else { const El& L = p.t == El::LINE ? p : q; const El& A = p.t == El::LINE ? q : p; P2 u = unit(L.b - L.a), f = A.c - L.a; double t = dot(f, u), h = fabs(crs(u, f)); if (h > A.R + 1e-6) return false;
            double k = sqrt(std::max(0., A.R * A.R - h * h)); c = {L.a + u * (t - k), L.a + u * (t + k)}; }
        out = c[0]; for (P2 k : c) if (len(k - near) < len(out - near)) out = k; return true; }
    static void retrimEnd(El& e, P2 p) { if (e.t == El::ARC) e.sweep = sweepOf(e.c, e.a, p, e.sweep > 0 ? 1 : -1); e.b = p; }
    static void retrimStart(El& e, P2 p) { if (e.t == El::ARC) e.sweep = sweepOf(e.c, p, e.b, e.sweep > 0 ? 1 : -1); e.a = p; }

    void blend(std::vector<El>& v) { // resolve RND / CHF
        for (size_t i = 0; i < v.size(); i++) if (v[i].t == El::RND || v[i].t == El::CHF) {
            curLine = v[i].st.line; if (i == 0 || i + 1 >= v.size() || !planar(v[i - 1]) || !planar(v[i + 1])) err("RND/CHF needs a contour element before and after");
            El &p = v[i - 1], &q = v[i + 1], m = v[i]; P2 K = p.b, d1 = edir(p), d2 = sdir(q); double tn = crs(d1, d2);
            if (fabs(tn) < 1e-7) { v.erase(v.begin() + i); i--; continue; }
            if (m.t == El::CHF) { if (p.t != El::LINE || q.t != El::LINE) err("CHF only between lines"); double h = acos(std::clamp(dot(d1, d2), -1., 1.)) / 2, t = m.len / (2 * cos(h));
                if (t > len(p.b - p.a) || t > len(q.b - q.a)) err("chamfer too large"); p.b = K - d1 * t; q.a = K + d2 * t; m.t = El::LINE; m.a = p.b; m.b = q.a; }
            else { double s = tn > 0 ? m.R : -m.R; El op = offs(p, s), oq = offs(q, s); P2 c; if (!isect(op, oq, K, c)) err("rounding radius not possible");
                auto foot = [&](const El& e) { if (e.t == El::LINE) { P2 u = unit(e.b - e.a); return e.a + u * dot(c - e.a, u); } return e.c + unit(c - e.c) * e.R; };
                P2 A = foot(p), B = foot(q); if (p.t == El::LINE && dot(A - p.a, d1) < -1e-6) err("rounding radius too large"); if (q.t == El::LINE && dot(q.b - B, d2) < -1e-6) err("rounding radius too large");
                retrimEnd(p, A); retrimStart(q, B); m.t = El::ARC; m.c = c; m.a = A; m.b = B; m.sweep = sweepOf(c, A, B, tn > 0 ? 1 : -1); }
            m.za = m.zb = p.zb; v[i] = m; } }

    void emit(const El& e, bool fromAct = true) {
        Seg s; s.st = e.st; s.a = fromAct ? act : e.a; s.b = e.b; s.za = az; s.zb = e.zb;
        if (e.t == El::ARC) { s.arc = true; s.c = e.c; s.R = e.R; s.a0 = ang(e.a - e.c); s.sweep = e.sweep; }
        if (s.length() > 1e-7) path.push_back(s); act = e.b; az = e.zb; }
    void line(P2 to, double z, const State& s) { El e; e.a = act; e.b = to; e.zb = z; e.st = s; emit(e); }
    void arc(P2 c, P2 to, double sweep, double z, const State& s) { El e; e.t = El::ARC; e.a = act; e.b = to; e.c = c; e.R = len(act - c); e.sweep = sweep; e.zb = z; e.st = s; if (fabs(sweep) > 1e-9) emit(e); }
    static bool tangent(P2 p, P2 c, double R, int s, P2& T) { P2 d = c - p; double D = len(d); if (D < R) return false; double a = ang(d) - s * asin(R / D); T = p + pol(a) * sqrt(D * D - R * R); return true; }

    void flush() {
        solveFk(); if (buf.empty()) return; std::vector<El> v; v.swap(buf); blend(v);
        if (!bufComp) { for (auto& e : v) emit(e); return; }
        int side = bufComp == 1 ? 1 : -1; double r = v[0].st.toolR, d = side * r;
        El ap, dp; bool hasA = false, hasD = false; if (v[0].t == El::APPR) { ap = v[0]; hasA = true; v.erase(v.begin()); }
        if (!v.empty() && v.back().t == El::DEP) { dp = v.back(); hasD = true; v.pop_back(); }
        if (!hasA) { // plain "L X Y RL": move to the point square to the start of the contour
            if (v.empty()) return; ap = v[0]; v.erase(v.begin()); if (v.empty()) { emit(ap); return; } }
        std::vector<size_t> pl; std::vector<El> o = v; for (size_t i = 0; i < v.size(); i++) if (planar(v[i])) { pl.push_back(i); o[i] = offs(v[i], d); }
        if (pl.empty()) err("contour with radius compensation has no elements");
        std::map<size_t, El> corner;
        for (size_t k = 0; k + 1 < pl.size(); k++) { El &A = o[pl[k]], &B = o[pl[k + 1]]; P2 K = v[pl[k]].b; if (len(A.b - B.a) < 1e-5) continue;
            double t = crs(edir(v[pl[k]]), sdir(v[pl[k + 1]]));
            if (t * side < 0 || (fabs(t) < 1e-9)) { El c; c.t = El::ARC; c.c = K; c.R = r; c.a = A.b; c.b = B.a; c.sweep = sweepOf(K, A.b, B.a, side > 0 ? -1 : 1); c.st = B.st; c.za = c.zb = A.zb; corner[pl[k]] = c; }
            else { P2 X; if (!isect(A, B, K + (left(edir(v[pl[k]])) + left(sdir(v[pl[k + 1]]))) * (d * .5), X)) { curLine = B.st.line; err("contour error: inner corner cannot be reached with this tool radius"); } retrimEnd(A, X); retrimStart(B, X); } }
        // approach
        P2 S = o[pl[0]].a, t = sdir(v[pl[0]]), n = left(t) * (double)side; double z = ap.zb;
        if (!hasA) line(S, z, ap.st);
        else if (ap.mode == "LT") { line(S - t * ap.len, z, ap.st); line(S, z, ap.st); }
        else if (ap.mode == "LN") { line(S + n * ap.len, z, ap.st); line(S, z, ap.st); }
        else { P2 c = S + n * ap.R; P2 T; if (ap.mode == "CT") T = c + rot(S - c, -side * ap.cca * DEG); else if (!tangent(act, c, ap.R, side, T)) { curLine = ap.st.line; err("APPR LCT: start point too close"); }
            line(T, z, ap.st); arc(c, S, sweepOf(c, T, S, side), z, ap.st); }
        for (size_t i = 0; i < o.size(); i++) { if (!planar(v[i])) { o[i].b = act; o[i].t = El::LINE; } emit(o[i]); auto c = corner.find(i); if (c != corner.end()) emit(c->second); }
        if (hasD) { const El& l = v[pl.back()]; P2 E = act, te = edir(l), ne = left(te) * (double)side; z = dp.zb;
            if (dp.mode == "LT") line(E + te * dp.len, z, dp.st); else if (dp.mode == "LN") line(E + ne * dp.len, z, dp.st);
            else { P2 c = E + ne * dp.R, T; if (dp.mode == "CT") { T = c + rot(E - c, side * dp.cca * DEG); arc(c, T, sweepOf(c, E, T, side), z, dp.st); }
                else { if (!tangent(dp.b, c, dp.R, -side, T)) { curLine = dp.st.line; err("DEP LCT: end point too close"); } arc(c, T, sweepOf(c, E, T, side), az, dp.st); line(dp.b, z, dp.st); } } }
    }
    // FK: chain of known circles joined by tangent lines (enough for handbook 10.6, example 1)
    void solveFk() {
        if (!inFk) return; inFk = false; std::vector<El> k; size_t b = 0; while (b < buf.size() && buf[b].t != El::FC && buf[b].t != El::FLT) b++;
        k.assign(buf.begin() + b, buf.end()); buf.resize(b); P2 p = fkStart; std::vector<El> out;
        for (size_t i = 0; i < k.size(); i++) { El e = k[i]; curLine = e.st.line; e.a = p;
            if (e.t == El::FC) { if (!e.known) err("FK: circle centre and radius required"); int s = e.sweep > 0 ? 1 : -1; P2 T;
                if (fabs(len(p - e.c) - e.R) > 0.01) err("FK: element does not connect to previous one");
                if (e.closed) T = fkStart; else if (e.hasEnd) T = e.b;
                else { if (i + 1 >= k.size() || k[i + 1].t != El::FLT) err("FK: contour not determined"); const El& L = k[i + 1];
                    if (L.hasEnd) { if (!tangent(L.b, e.c, e.R, -s, T)) err("FK: no tangent"); }
                    else { if (i + 2 >= k.size() || k[i + 2].t != El::FC || !k[i + 2].known) err("FK: contour not determined"); const El& N = k[i + 2]; int s2 = N.sweep > 0 ? 1 : -1;
                        P2 D = N.c - e.c; double h = s2 * N.R - s * e.R; if (fabs(h) > len(D)) err("FK: no common tangent"); P2 u = pol(ang(D) - asin(h / len(D))), nn = left(u);
                        T = e.c - nn * (s * e.R); k[i + 1].b = N.c - nn * (s2 * N.R); k[i + 1].hasEnd = true; } }
                e.t = El::ARC; e.b = T; e.sweep = sweepOf(e.c, p, T, s); }
            else { if (!e.hasEnd) err("FK: line not determined"); e.t = El::LINE; }
            p = e.b; e.za = e.zb = pz; out.push_back(e); }
        buf.insert(buf.end(), out.begin(), out.end()); prog = rot(p - shift, -rotA); }

    void event(Kind k, double t) { flush(); Seg s; s.kind = k; s.a = s.b = act; s.za = s.zb = az; s.dwell = t; s.st = st; path.push_back(s); }
    double cqv(int n) const { auto i = cq.find(n); if (i == cq.end()) err("cycle parameter Q" + std::to_string(n) + " missing"); return i->second; }
    void cycle() {
        flush(); if (!cyc) err("CYCL CALL without active cycle"); State f = st, g = st; g.rapid = true; f.rapid = false; f.line = g.line = curLine;
        for (auto& k : cq) { auto i = cqOver.find(k.first); if (i != cqOver.end()) k.second = i->second; }
        double top = cqv(203) + shz, safe = top + cqv(200), bot = top + cqv(201), z2 = top + std::max(cqv(200), cqv(204)); f.feed = cqv(206) / 60;
        if (cqv(201) >= 0) err("cycle depth Q201 must be negative");
        line(act, safe, g); double z = top, q = cyc == 200 ? fabs(cqv(202)) : 1e9; if (q <= 0) err("cycle infeed Q202 must not be 0");
        while (z > bot + 1e-9) { double nz = std::max(bot, z - q); if (z < top) line(act, z + 0.2, g); line(act, nz, f); z = nz;
            if (z > bot + 1e-9) { line(act, safe, g); if (cqv(210) > 0) dwell(cqv(210), f); } else if (cqv(211) > 0) dwell(cqv(211), f); }
        if (cyc == 201 && cqv(208) > 0) { State b = f; b.feed = cqv(208) / 60; line(act, safe, b); } else line(act, safe, g);
        line(act, z2, g); pz = az - shz; }
    void dwell(double t, const State& s) { Seg d; d.kind = DWELL; d.a = d.b = act; d.za = d.zb = az; d.dwell = t; d.st = s; path.push_back(d); }
    std::map<int, double> cqOver;

    void setComp(const Words& w) { if (w.comp >= 0 && w.comp != comp) { flush(); comp = w.comp; } if (buf.empty()) bufComp = comp; }
    State stf(const Words& w) { for (int m : w.m) { if (m == 3 || m == 4 || m == 13) st.spindle = true; if (m == 5) st.spindle = false; if (m == 8 || m == 13) st.coolant = true; if (m == 9) st.coolant = false; }
        if (w.hasF) st.feed = w.f / 60; State s = st; s.rapid = w.fmax; s.line = curLine; return s; }
    bool post(const Words& w) { bool end = false; for (int m : w.m) switch (m) { case 2: case 30: end = true; break; case 99: cycle(); break;
            case 0: case 1: event(DWELL, 1); break; case 3: case 4: case 5: case 6: case 8: case 9: case 13: break; default: err("unsupported M function M" + std::to_string(m)); }
        return end; }
    P2 target(const Words& w, double& z) const { P2 p = prog; z = pz;
        if (w.has("X")) p.x = (w.in("X") ? prog.x : 0) + w.get("X"); if (w.has("Y")) p.y = (w.in("Y") ? prog.y : 0) + w.get("Y"); if (w.has("Z")) z = (w.in("Z") ? pz : 0) + w.get("Z"); return p; }
    void push(El e, P2 to, double z) { e.a = tf(prog); e.b = tf(to); e.za = pz + shz; e.zb = z + shz; if (e.t == El::ARC) e.R = len(e.a - e.c);
        if (planar(e)) lastDir = edir(e); buf.push_back(e); prog = to; pz = z; }

    // ---------------------------------------------------------------- execution
    bool gotoIf(const Block& b, size_t& pc, int fn) { // FN 9: IF a EQU b GOTO LBL n
        const std::string& t = b.text; size_t i = t.find("IF"), g = t.find("GOTO"); static const char* ops[] = {"EQU", "NE", "GT", "LT"}; const char* op = ops[fn - 9]; size_t o = t.find(op);
        if (i == std::string::npos || g == std::string::npos || o == std::string::npos) err("malformed jump");
        auto tr = [](std::string s) { while (!s.empty() && s.back() == ' ') s.pop_back(); return s; };
        double x = val(tr(t.substr(i + 2, o - i - 2))), y = val(tr(t.substr(o + strlen(op), g - o - strlen(op)))); bool c = fn == 9 ? fabs(x - y) < 1e-9 : fn == 10 ? fabs(x - y) >= 1e-9 : fn == 11 ? x > y : x < y;
        if (c) pc = label(b.w.back()); return c; }
    size_t label(std::string n) const { auto i = lbl.find(n); if (i == lbl.end()) err("label " + n + " not found"); return i->second; }

    void run() {
        std::vector<size_t> stack; std::map<size_t, int> reps; size_t pc = 0; long guard = 0; act = prog = {0, 0}; az = pz = 250; bool ended = false;
        while (pc < blk.size() && !ended) {
            if (++guard > 5000000) err("program does not terminate"); const Block& b = blk[pc]; curLine = b.line; const std::string& k = b.w[0]; size_t next = pc + 1; st.line = b.line;
            if (k == "BEGIN") { if (b.w.size() > 2) name = b.w[2]; if (b.w.back() == "INCH") err("INCH programs are not supported"); }
            else if (k == "END") ended = true;
            else if (k == "BLK") { if (b.w.size() < 4 || b.w[1] != "FORM") err("only BLK FORM 0.1/0.2"); bool lo = b.w[2] == "0.1"; if (!lo && b.w[2] != "0.2") err("only BLK FORM 0.1/0.2 (cuboid)"); size_t f = 3;
                if (lo) { if (b.w[3] != "Z") err("only tool axis Z is supported"); f = 4; } Words w = words(b, f); double* t = lo ? bmin : bmax; const char* ax[] = {"X", "Y", "Z"}; for (int i = 0; i < 3; i++) t[i] = (w.in(ax[i]) ? bmin[i] : 0) + w.get(ax[i]); }
            else if (k == "TOOL" && b.w.size() > 2 && b.w[1] == "DEF") { Tool t; int n = atoi(b.w[2].c_str()); for (size_t i = 3; i < b.w.size(); i++) { const std::string& s = b.w[i]; if (s[0] == 'L') t.L = val(s.substr(1)); else if (s.rfind("R2", 0) == 0 && s.size() > 2 && (s[2] == '+' || s[2] == '=')) t.R2 = val(s.substr(s[2] == '=' ? 3 : 2)); else if (s[0] == 'R') t.R = val(s.substr(1)); else err("unknown word '" + s + "'"); } tools[n] = t; }
            else if (k == "TOOL" && b.w.size() > 2 && b.w[1] == "CALL") { flush(); comp = 0; int n = atoi(b.w[2].c_str()); size_t f = 3; if (b.w.size() > 3 && b.w[3].size() == 1 && isalpha((unsigned char)b.w[3][0])) { if (b.w[3] != "Z") err("only tool axis Z is supported"); f = 4; }
                auto t = tools.find(n); if (t == tools.end()) err("tool " + b.w[2] + " is not defined (TOOL DEF or tool table)"); Words w = words(b, f); if (w.has("S")) st.S = w.get("S"); if (w.hasF) st.feed = w.f / 60;
                bool change = n != st.tool; st.tool = n; st.toolR = t->second.R + w.get("DR"); st.toolL = t->second.L + w.get("DL"); if (change) { st.spindle = false; event(TOOLCHANGE, toolChangeTime); } }
            else if (k == "L" || k == "LP" || k == "FL") { Words w = words(b, 1); setComp(w); El e; e.st = stf(w); double z; P2 p = target(w, z); if (k == "LP") { double pr = w.has("PR") ? w.get("PR") + (w.in("PR") ? len(prog - cc) : 0) : len(prog - cc), pa = w.has("PA") ? w.get("PA") * DEG + (w.in("PA") ? ang(prog - cc) : 0) : ang(prog - cc); p = cc + pol(pa) * pr; }
                if (len(p - prog) > 1e-9 || fabs(z - pz) > 1e-9 || (comp && buf.empty())) { if (k == "FL") err("use FLT (tangential FK line) or L"); push(e, p, z); } if (!comp) flush0(pc); ended = post(w); }
            else if (k == "CC") { Words w = words(b, 1); double z; cc = b.w.size() == 1 ? prog : target(w, z); }
            else if (k == "C" || k == "CR" || k == "CT" || k == "CP") { Words w = words(b, 1); setComp(w); El e; e.t = El::ARC; e.st = stf(w); double z; P2 p = target(w, z);
                if (k == "C") { if (!w.dr) err("DR+ or DR- required"); if (fabs(len(p - cc) - len(prog - cc)) > 0.016) err("circle end point incorrect"); e.c = tf(cc); e.sweep = sweepOf(cc, prog, p, w.dr); }
                else if (k == "CP") { double a = w.in("PA") ? w.get("PA") * DEG : 0; if (w.in("PA")) { if (w.dr && a * w.dr < 0) a = -a; e.sweep = a; p = cc + rot(prog - cc, a); } else { p = cc + pol(w.get("PA") * DEG) * len(prog - cc); if (!w.dr) err("DR+ or DR- required"); e.sweep = sweepOf(cc, prog, p, w.dr); } e.c = tf(cc); }
                else if (k == "CR") { double R = w.get("R"); if (!w.dr || R == 0) err("CR needs R and DR"); P2 d = p - prog; double L = len(d); if (L < 1e-9 || L > 2 * fabs(R) + 1e-4) err("radius too small for CR"); double h = sqrt(std::max(0., R * R - L * L / 4)); double s = (w.dr > 0) == (R > 0) ? 1 : -1; P2 c = prog + d * .5 + left(unit(d)) * (h * s); e.c = tf(c); e.sweep = sweepOf(c, prog, p, w.dr); }
                else { if (buf.empty() && !path.empty() && !comp) { double d[3]; path.back().dir(1, d); lastDir = unit({d[0], d[1]}); } P2 a = tf(prog), q = tf(p), n = left(lastDir), d = q - a; double h = 2 * dot(d, n); if (fabs(h) < 1e-9) e.t = El::LINE; else { double R = dot(d, d) / h; e.c = a + n * R; e.sweep = sweepOf(e.c, a, q, R > 0 ? 1 : -1); } }
                push(e, p, z); if (!comp) flush0(pc); ended = post(w); }
            else if (k == "RND" || k == "CHF") { El e; e.st = st; Words w; std::string s = b.text.substr(3); if (k == "RND") { w = words(b, 1); e.t = El::RND; e.R = w.get("R"); if (e.R <= 0) err("RND needs R"); } else { std::vector<std::string> t = b.w; if (t.size() < 2) err("CHF needs a length"); e.t = El::CHF; e.len = val(t[1]); } if (w.hasF) e.st.feed = w.f / 60; buf.push_back(e); }
            else if (k == "APPR") { if (b.w.size() < 2) err("APPR type missing"); flush(); Words w = words(b, 2); if (w.comp <= 0) err("APPR needs RL or RR"); comp = w.comp; bufComp = comp; El e; e.t = El::APPR; e.mode = b.w[1]; e.st = stf(w); double z; P2 p = target(w, z); e.R = w.get("R"); e.len = w.get("LEN"); e.cca = w.get("CCA", 90);
                if (e.mode != "LT" && e.mode != "LN" && e.mode != "CT" && e.mode != "LCT") err("APPR type not supported"); if (e.mode.back() == 'T' && e.mode != "LT" && e.R <= 0) err("APPR needs R"); e.zb = z + shz; buf.push_back(e); prog = p; pz = z; post(w); }
            else if (k == "DEP") { if (!comp || b.w.size() < 2) err("DEP without compensated contour"); Words w = words(b, 2); solveFk(); El e; e.t = El::DEP; e.mode = b.w[1]; e.st = stf(w); double z; P2 p = target(w, z); e.R = w.get("R"); e.len = w.get("LEN"); e.cca = w.get("CCA", 90); e.zb = z + shz; e.b = tf(p);
                if (e.mode != "LT" && e.mode != "LN" && e.mode != "CT" && e.mode != "LCT") err("DEP type not supported"); buf.push_back(e); flush(); comp = bufComp = 0; prog = rot(act - shift, -rotA); pz = az - shz; ended = post(w); }
            else if (k == "FC" || k == "FCT" || k == "FLT") { Words w = words(b, 1); if (!inFk) { inFk = true; fkStart = tf(prog); } El e; e.st = stf(w); e.t = k == "FLT" ? El::FLT : El::FC; e.R = w.get("R"); e.sweep = w.dr; e.known = w.has("CCX") && w.has("CCY") && e.R > 0 && w.dr; e.c = tf({w.get("CCX"), w.get("CCY")}); for (auto& f : w.flags) if (f == "CLSD-") e.closed = true;
                if (w.has("X") && w.has("Y")) { double z; e.b = tf(target(w, z)); e.hasEnd = true; } buf.push_back(e); }
            else if (k == "CYCL") {
                if (b.w.size() > 1 && b.w[1] == "CALL") { Words w = words(b, 2); stf(w); cycle(); ended = post(w); }
                else if (b.w.size() > 2 && b.w[1] == "DEF") { const std::string& c = b.w[2];
                    if (c == "200" || c == "201") { cyc = atoi(c.c_str()); cq.clear(); cqOver.clear(); cq[202] = 5; cq[210] = 0; cq[211] = 0; cq[208] = 0; for (auto& l : b.qraw) { size_t e = l.find('='); if (e == std::string::npos) err("cycle parameter without value"); int n = atoi(l.c_str() + 1); std::string r = l.substr(e + 1); r.erase(std::remove(r.begin(), r.end(), ' '), r.end()); double x = val(r); cq[n] = x; Q[n] = x; } }
                    else if (c == "7.0" || c == "10.0" || c == "9.0") {}
                    else if (c == "7.1" || c == "7.2" || c == "7.3") { flush(); Words w = words(b, 3); P2 a = rot(prog, rotA) + shift; double z = pz + shz; if (w.has("X")) shift.x = w.get("X") + (w.in("X") ? shift.x : 0); if (w.has("Y")) shift.y = w.get("Y") + (w.in("Y") ? shift.y : 0); if (w.has("Z")) shz = w.get("Z") + (w.in("Z") ? shz : 0); prog = rot(a - shift, -rotA); pz = z - shz; }
                    else if (c == "10.1") { flush(); std::string r = b.w.size() > 3 ? b.w[3] : ""; P2 a = tf(prog); if (r.rfind("IROT", 0) == 0) rotA += val(r.substr(4)) * DEG; else if (r.rfind("ROT", 0) == 0) rotA = val(r.substr(3)) * DEG; else err("ROT expected"); prog = rot(a - shift, -rotA); }
                    else if (c == "9.1") { size_t p = b.text.rfind(' '); event(DWELL, val(b.text.substr(p + 1))); }
                    else err("cycle " + c + " is not supported"); }
                else err("malformed CYCL block"); }
            else if (k == "LBL") { if (b.w.size() > 1 && b.w[1] == "0" && !stack.empty()) { next = stack.back(); stack.pop_back(); } }
            else if (k == "CALL") { if (b.w.size() < 3 || b.w[1] != "LBL") err("only CALL LBL is supported"); size_t t = label(b.w[2]);
                if (b.w.size() > 3) { std::string r = b.w[3] == "REP" && b.w.size() > 4 ? b.w[4] : b.w[3].substr(std::min<size_t>(3, b.w[3].size())); size_t s = r.find('/'); if (s != std::string::npos) r = r.substr(0, s); int n = (int)val(r); auto i = reps.find(pc); if (i == reps.end()) i = reps.emplace(pc, n).first; if (i->second > 0) { i->second--; next = t; } else reps.erase(i); }
                else { if (stack.size() > 8) err("subprogram nesting too deep"); stack.push_back(next); next = t; } }
            else if (k == "FN") { size_t c = b.text.find(':'); if (c == std::string::npos) err("malformed FN block"); int fn = atoi(b.text.substr(2).c_str()); if (fn >= 9 && fn <= 12) { size_t t = next; if (gotoIf(b, t, fn)) next = t; }
                else { size_t e = b.text.find('='), q = b.text.find('Q', c); if (e == std::string::npos || q == std::string::npos) err("malformed FN block"); int n = atoi(b.text.c_str() + q + 1); std::string r = b.text.substr(e + 1); auto rep = [&](const char* a, const char* to) { size_t p; while ((p = r.find(a)) != std::string::npos) r.replace(p, strlen(a), to); }; double x;
                    if (fn <= 7 && fn >= 0) { rep("DIV", "/"); x = val(r); } else if (fn == 8 || fn == 13) { size_t p = r.find(fn == 8 ? "LEN" : "ANG"); if (p == std::string::npos) err("malformed FN block"); double u = val(trim(r.substr(0, p))), v = val(trim(r.substr(p + 3))); x = fn == 8 ? std::hypot(u, v) : fmod(atan2(u, v) / DEG + 360, 360); } else err("FN " + std::to_string(fn) + " is not supported"); Q[n] = x; cqOver[n] = x; } }
            else if (isQLine(k) || (k[0] == 'Q' && b.w.size() > 1 && b.w[1] == "=")) { size_t e = b.text.find('='); if (e == std::string::npos) err("'=' expected"); int n = atoi(k.c_str() + 1); Q[n] = val(trim(b.text.substr(e + 1))); cqOver[n] = Q[n]; }
            else if (k == "STOP") { Words w = words(b, 1); stf(w); event(DWELL, 1); ended = post(w); }
            else if (k[0] == 'M' && k.size() > 1 && isdigit((unsigned char)k[1])) { flush(); Words w = words(b, 0); stf(w); ended = post(w); }
            else if (k == "*" || k[0] == '*') {}
            else err("unsupported block '" + k + "'");
            pc = next;
        }
        flush();
    }
    // uncompensated motion can be emitted immediately unless a RND/CHF follows
    void flush0(size_t pc) { if (pc + 1 < blk.size()) { const std::string& n = blk[pc + 1].w[0]; if (n == "RND" || n == "CHF") return; } flush(); }
    static std::string trim(std::string s) { size_t a = s.find_first_not_of(' '); if (a == std::string::npos) return ""; return s.substr(a, s.find_last_not_of(' ') - a + 1); }
};
} // namespace kt
