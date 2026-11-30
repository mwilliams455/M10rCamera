// Drives the real m10rRender.cpp JNI entry points on host.
#include <android/bitmap.h>
#include <jni.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
extern "C" jlong Java_com_particlesdevs_photoncamera_m10r_M10RNativeRenderer_nativeEdgePass(JNIEnv*, jclass, jobject, jint);
extern "C" jlong Java_com_particlesdevs_photoncamera_m10r_M10RNativeRenderer_nativeDetailPass4A(JNIEnv*, jclass, jobject, jint, jdoubleArray, jdoubleArray);
struct HostArray { std::vector<double> v; };
static jsize JNICALL getLen(JNIEnv*, jarray a) { return (jsize)reinterpret_cast<HostArray*>(a)->v.size(); }
static void JNICALL getD(JNIEnv*, jdoubleArray a, jsize s, jsize n, jdouble* out) { std::memcpy(out, reinterpret_cast<HostArray*>(a)->v.data() + s, n * sizeof(double)); }
static void JNICALL setD(JNIEnv*, jdoubleArray a, jsize s, jsize n, const jdouble* in) { std::memcpy(reinterpret_cast<HostArray*>(a)->v.data() + s, in, n * sizeof(double)); }
static bool readAll(const char* p, void* d, size_t n) { FILE* f = std::fopen(p, "rb"); if (!f) return false; bool ok = std::fread(d, 1, n, f) == n; std::fclose(f); return ok; }
static bool same(const char* p, const std::vector<uint8_t>& img) { std::vector<uint8_t> r(img.size()); return readAll(p, r.data(), r.size()) && r == img; }
int main(int argc, char** argv) {
    if (argc < 6) return 2;
    const int w = std::atoi(argv[2]), h = std::atoi(argv[3]);
    std::vector<uint8_t> pre(static_cast<size_t>(w) * h * 4);
    if (!readAll(argv[1], pre.data(), pre.size())) return 3;
    JNINativeInterface_ fn; std::memset(&fn, 0, sizeof(fn));
    fn.GetArrayLength = getLen; fn.GetDoubleArrayRegion = getD; fn.SetDoubleArrayRegion = setD;
    JNIEnv_ envObj; envObj.functions = &fn; JNIEnv* env = &envObj;
    // 1) Original DETAIL3D entry point.
    std::vector<uint8_t> a = pre; HostBitmap ba{a.data(), (uint32_t)w, (uint32_t)h, (uint32_t)w * 4};
    jlong n3 = Java_com_particlesdevs_photoncamera_m10r_M10RNativeRenderer_nativeEdgePass(env, nullptr, reinterpret_cast<jobject>(&ba), 1000);
    std::printf("nativeEdgePass affected=%lld identical_to_header_3d_mode=%d\n", (long long)n3, same(argv[4], a));
    // 2) DETAIL4A entry point with the Java default option vector.
    HostArray opts{{1, 1, 2, 0.8, 0.5, 1.5, 6, 2.0, 1.5, 3.0, 1.75, 4, 64}}, stats{std::vector<double>(16 + 4 * 32, -1)};
    std::vector<uint8_t> b = pre; HostBitmap bb{b.data(), (uint32_t)w, (uint32_t)h, (uint32_t)w * 4};
    jlong n4 = Java_com_particlesdevs_photoncamera_m10r_M10RNativeRenderer_nativeDetailPass4A(env, nullptr, reinterpret_cast<jobject>(&bb), 1000,
            reinterpret_cast<jdoubleArray>(&opts), reinterpret_cast<jdoubleArray>(&stats));
    std::printf("nativeDetailPass4A affected=%lld identical_to_header_4a=%d stats_rev=%.0f luma=%.0f chroma=%.0f core=[%.1f,%.1f] affected_stat=%.0f\n",
                (long long)n4, same(argv[5], b), stats.v[0], stats.v[1], stats.v[2], stats.v[3], stats.v[4], stats.v[5]);
    // 3) Rejections.
    HostArray shortOpts{{1, 1}};
    jlong bad = Java_com_particlesdevs_photoncamera_m10r_M10RNativeRenderer_nativeDetailPass4A(env, nullptr, reinterpret_cast<jobject>(&bb), 1000,
            reinterpret_cast<jdoubleArray>(&shortOpts), reinterpret_cast<jdoubleArray>(&stats));
    HostArray nanOpts = opts; nanOpts.v[3] = 0.0 / 0.0;
    jlong badNan = Java_com_particlesdevs_photoncamera_m10r_M10RNativeRenderer_nativeDetailPass4A(env, nullptr, reinterpret_cast<jobject>(&bb), 1000,
            reinterpret_cast<jdoubleArray>(&nanOpts), reinterpret_cast<jdoubleArray>(&stats));
    std::printf("short options -> %lld, NaN option -> %lld\n", (long long)bad, (long long)badNan);
    return (same(argv[4], a) && same(argv[5], b) && bad < 0 && badNan < 0) ? 0 : 1;
}
