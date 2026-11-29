// Host harness: runs m10rDetail4A.h on a raw RGBA file.
// usage: detail4a_host in.rgba out.rgba width height iso scale_u16.bin mode [stats.txt]
// mode: 4a = DETAIL4A defaults, 3d = DETAIL3D control (no NR, fixed core)
#include "m10rDetail4A.h"
#include <cstdio>
#include <cstdlib>
#include <string>
int main(int argc, char** argv) {
    if (argc < 8) { std::fprintf(stderr, "usage\n"); return 2; }
    const int w = std::atoi(argv[3]), h = std::atoi(argv[4]), iso = std::atoi(argv[5]);
    std::vector<uint8_t> img(static_cast<size_t>(w) * h * 4);
    std::vector<uint16_t> tab(16384);
    FILE* f = std::fopen(argv[1], "rb"); if (!f || std::fread(img.data(), 1, img.size(), f) != img.size()) return 3; std::fclose(f);
    f = std::fopen(argv[6], "rb"); if (!f || std::fread(tab.data(), 2, 16384, f) != 16384) return 4; std::fclose(f);
    m10r_detail4a::Options o;
    if (std::string(argv[7]) == "3d") { o.noiseReduction = false; o.adaptiveCoring = false; }
    m10r_detail4a::Stats st;
    const int64_t a = m10r_detail4a::run(img.data(), w, h, w * 4, iso, tab.data(), o, st);
    f = std::fopen(argv[2], "wb"); std::fwrite(img.data(), 1, img.size(), f); std::fclose(f);
    FILE* s = argc > 8 ? std::fopen(argv[8], "w") : stdout;
    std::fprintf(s, "affected %lld\nluma_nr %d\nchroma_nr %d\ncore_min %.3f\ncore_max %.3f\nnr_ms %.1f\nedge_ms %.1f\nscratch_bytes %lld\n",
                 (long long)a, st.lumaNrApplied, st.chromaNrApplied, st.coreMin, st.coreMax, st.nrMs, st.edgeMs, (long long)st.scratchBytes);
    auto arr = [&](const char* n, const double* v) { std::fprintf(s, "%s", n); for (int i = 0; i < m10r_detail4a::NB; ++i) std::fprintf(s, " %.6f", v[i]); std::fprintf(s, "\n"); };
    arr("sigmaY", st.sigmaY); arr("sigmaCb", st.sigmaCb); arr("sigmaCr", st.sigmaCr); arr("sigmaHp", st.sigmaHp);
    if (s != stdout) std::fclose(s);
    return 0;
}
