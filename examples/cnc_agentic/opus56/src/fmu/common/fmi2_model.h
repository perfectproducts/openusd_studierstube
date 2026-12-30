// Minimal FMI 2.0 co-simulation glue. A model derives from fmi2x::Model, registers its
// variables in the constructor (value reference == registration order per type) and
// implements init()/step(). modelDescription.xml is generated from the same registry
// (exported function cncDescribe), so binary and description cannot drift apart.
#pragma once
#include "fmi2Functions.h"
#include <cstdarg>
#include <cstdio>
#include <cstring>
#include <stdexcept>
#include <string>
#include <vector>

namespace fmi2x {

struct Var { std::string name, causality, variability, unit, desc; char type; void* ptr; };

struct Model {
    std::vector<Var> reals, ints, bools, strs;
    std::string resources;                 // local path of the FMU resources directory
    fmi2CallbackFunctions cb{};
    std::string instance, strOut;
    bool logging = false;

    void R(const char* n, double* p, const char* c, const char* u, const char* d) { reals.push_back({n, c, vary(c), u, d, 'R', p}); }
    void I(const char* n, int* p, const char* c, const char* d) { ints.push_back({n, c, vary(c, true), "", d, 'I', p}); }
    void B(const char* n, int* p, const char* c, const char* d) { bools.push_back({n, c, vary(c, true), "", d, 'B', p}); }
    void S(const char* n, std::string* p, const char* c, const char* d) { strs.push_back({n, c, vary(c, true), "", d, 'S', p}); }
    static std::string vary(const char* c, bool disc = false) {
        return !strcmp(c, "parameter") ? "fixed" : disc ? "discrete" : "continuous";
    }
    void log(fmi2Status st, const char* fmt, ...) {
        char buf[1024]; va_list a; va_start(a, fmt); vsnprintf(buf, sizeof buf, fmt, a); va_end(a);
        if (cb.logger && (logging || st >= fmi2Warning)) cb.logger(cb.componentEnvironment, instance.c_str(), st, "model", "%s", buf);
    }
    virtual ~Model() = default;
    virtual void init() = 0;
    virtual void step(double t, double h) = 0;
    virtual void terminate() {}
};

Model* create();                           // provided by the concrete model
extern const char* const GUID;

inline std::string uriToPath(const char* uri) {
    std::string s = uri ? uri : "";
    if (s.rfind("file:", 0) == 0) { s = s.substr(5); while (s.size() > 1 && s[0] == '/' && s[1] == '/') s = s.substr(1);
        if (s.size() > 2 && s[0] == '/' && s[2] == ':') s = s.substr(1); }
    std::string o;
    for (size_t i = 0; i < s.size(); i++)
        if (s[i] == '%' && i + 2 < s.size()) { o += (char)strtol(s.substr(i + 1, 2).c_str(), nullptr, 16); i += 2; } else o += s[i];
    return o;
}
inline std::string esc(const std::string& s) {
    std::string o; for (char c : s) { if (c == '&') o += "&amp;"; else if (c == '<') o += "&lt;"; else if (c == '>') o += "&gt;"; else if (c == '"') o += "&quot;"; else o += c; } return o;
}
inline std::string describe(Model& m) {
    std::string v, outs; char b[64]; int idx = 0;
    auto emit = [&](const std::vector<Var>& L) {
        for (size_t i = 0; i < L.size(); i++) {
            const Var& x = L[i]; idx++;
            v += "    <ScalarVariable name=\"" + x.name + "\" valueReference=\"" + std::to_string(i) + "\" causality=\"" + x.causality + "\" variability=\"" + x.variability + "\"";
            if (x.causality == "parameter") v += " initial=\"exact\"";
            v += " description=\"" + esc(x.desc) + "\">";
            bool start = x.causality != "output";
            switch (x.type) {
            case 'R': v += "<Real"; if (!x.unit.empty()) v += " unit=\"" + esc(x.unit) + "\""; if (start) { snprintf(b, 64, " start=\"%.10g\"", *(double*)x.ptr); v += b; } break;
            case 'I': v += "<Integer"; if (start) v += " start=\"" + std::to_string(*(int*)x.ptr) + "\""; break;
            case 'B': v += "<Boolean"; if (start) v += std::string(" start=\"") + (*(int*)x.ptr ? "true" : "false") + "\""; break;
            case 'S': v += "<String"; if (start) v += " start=\"" + esc(*(std::string*)x.ptr) + "\""; break;
            }
            v += "/></ScalarVariable>\n";
            if (x.causality == "output") outs += "      <Unknown index=\"" + std::to_string(idx) + "\"/>\n";
        }
    };
    emit(m.reals); emit(m.ints); emit(m.bools); emit(m.strs);
    return "  <ModelVariables>\n" + v + "  </ModelVariables>\n  <ModelStructure>\n    <Outputs>\n" + outs +
           "    </Outputs>\n    <InitialUnknowns>\n" + outs + "    </InitialUnknowns>\n  </ModelStructure>\n";
}
} // namespace fmi2x

#ifdef FMI2_IMPLEMENT
using fmi2x::Model;
#define M ((Model*)c)
#define GUARD(body) try { body; return fmi2OK; } catch (const std::exception& e) { M->log(fmi2Error, "%s", e.what()); return fmi2Error; }
extern "C" {
__declspec(dllexport) const char* cncDescribe() { static std::string s; Model* m = fmi2x::create(); s = fmi2x::describe(*m); delete m; return s.c_str(); }
FMI2_Export const char* fmi2GetTypesPlatform() { return fmi2TypesPlatform; }
FMI2_Export const char* fmi2GetVersion() { return fmi2Version; }
FMI2_Export fmi2Component fmi2Instantiate(fmi2String name, fmi2Type type, fmi2String guid, fmi2String res, const fmi2CallbackFunctions* cb, fmi2Boolean, fmi2Boolean log) {
    if (type != fmi2CoSimulation || !guid || strcmp(guid, fmi2x::GUID)) return nullptr;
    Model* m = fmi2x::create(); m->instance = name ? name : ""; m->logging = log; if (cb) m->cb = *cb; m->resources = fmi2x::uriToPath(res); return m;
}
FMI2_Export void fmi2FreeInstance(fmi2Component c) { delete M; }
FMI2_Export fmi2Status fmi2SetDebugLogging(fmi2Component c, fmi2Boolean on, size_t, const fmi2String[]) { M->logging = on; return fmi2OK; }
FMI2_Export fmi2Status fmi2SetupExperiment(fmi2Component, fmi2Boolean, fmi2Real, fmi2Real, fmi2Boolean, fmi2Real) { return fmi2OK; }
FMI2_Export fmi2Status fmi2EnterInitializationMode(fmi2Component) { return fmi2OK; }
FMI2_Export fmi2Status fmi2ExitInitializationMode(fmi2Component c) { GUARD(M->init()) }
FMI2_Export fmi2Status fmi2Terminate(fmi2Component c) { GUARD(M->terminate()) }
FMI2_Export fmi2Status fmi2Reset(fmi2Component) { return fmi2Error; }
#define ACCESS(NAME, T, LIST, GET, SET) \
FMI2_Export fmi2Status fmi2Get##NAME(fmi2Component c, const fmi2ValueReference vr[], size_t n, T v[]) { for (size_t i = 0; i < n; i++) { if (vr[i] >= M->LIST.size()) return fmi2Error; void* p = M->LIST[vr[i]].ptr; v[i] = GET; } return fmi2OK; } \
FMI2_Export fmi2Status fmi2Set##NAME(fmi2Component c, const fmi2ValueReference vr[], size_t n, const T v[]) { for (size_t i = 0; i < n; i++) { if (vr[i] >= M->LIST.size()) return fmi2Error; void* p = M->LIST[vr[i]].ptr; SET; } return fmi2OK; }
ACCESS(Real, fmi2Real, reals, *(double*)p, *(double*)p = v[i])
ACCESS(Integer, fmi2Integer, ints, *(int*)p, *(int*)p = v[i])
ACCESS(Boolean, fmi2Boolean, bools, *(int*)p, *(int*)p = v[i])
ACCESS(String, fmi2String, strs, ((std::string*)p)->c_str(), *(std::string*)p = v[i] ? v[i] : "")
FMI2_Export fmi2Status fmi2DoStep(fmi2Component c, fmi2Real t, fmi2Real h, fmi2Boolean) { GUARD(M->step(t, h)) }
FMI2_Export fmi2Status fmi2CancelStep(fmi2Component) { return fmi2Error; }
FMI2_Export fmi2Status fmi2GetFMUstate(fmi2Component, fmi2FMUstate*) { return fmi2Error; }
FMI2_Export fmi2Status fmi2SetFMUstate(fmi2Component, fmi2FMUstate) { return fmi2Error; }
FMI2_Export fmi2Status fmi2FreeFMUstate(fmi2Component, fmi2FMUstate*) { return fmi2Error; }
FMI2_Export fmi2Status fmi2SerializedFMUstateSize(fmi2Component, fmi2FMUstate, size_t*) { return fmi2Error; }
FMI2_Export fmi2Status fmi2SerializeFMUstate(fmi2Component, fmi2FMUstate, fmi2Byte[], size_t) { return fmi2Error; }
FMI2_Export fmi2Status fmi2DeSerializeFMUstate(fmi2Component, const fmi2Byte[], size_t, fmi2FMUstate*) { return fmi2Error; }
FMI2_Export fmi2Status fmi2GetDirectionalDerivative(fmi2Component, const fmi2ValueReference[], size_t, const fmi2ValueReference[], size_t, const fmi2Real[], fmi2Real[]) { return fmi2Error; }
FMI2_Export fmi2Status fmi2SetRealInputDerivatives(fmi2Component, const fmi2ValueReference[], size_t, const fmi2Integer[], const fmi2Real[]) { return fmi2Error; }
FMI2_Export fmi2Status fmi2GetRealOutputDerivatives(fmi2Component, const fmi2ValueReference[], size_t, const fmi2Integer[], fmi2Real[]) { return fmi2Error; }
FMI2_Export fmi2Status fmi2GetStatus(fmi2Component, const fmi2StatusKind, fmi2Status*) { return fmi2Discard; }
FMI2_Export fmi2Status fmi2GetRealStatus(fmi2Component, const fmi2StatusKind, fmi2Real*) { return fmi2Discard; }
FMI2_Export fmi2Status fmi2GetIntegerStatus(fmi2Component, const fmi2StatusKind, fmi2Integer*) { return fmi2Discard; }
FMI2_Export fmi2Status fmi2GetBooleanStatus(fmi2Component, const fmi2StatusKind, fmi2Boolean*) { return fmi2Discard; }
FMI2_Export fmi2Status fmi2GetStringStatus(fmi2Component, const fmi2StatusKind, fmi2String*) { return fmi2Discard; }
}
#endif
