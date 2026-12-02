// Compare the actual JPEG JNI entry points with a separately built 1.69.13 renderer.
#include <android/bitmap.h>
#include <jni.h>
#include <dlfcn.h>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <stdexcept>
#include <vector>

extern "C" jlong Java_com_particlesdevs_photoncamera_m10r_M10RJpegNative_detail(
        JNIEnv*, jclass, jobject, jint, jint, jdoubleArray, jdoubleArray);
extern "C" jint Java_com_particlesdevs_photoncamera_m10r_M10RJpegNative_monochrome(JNIEnv*, jclass, jobject);
using Header = std::vector<double>;
using Image = std::vector<uint8_t>;
using Standard = jlong (*)(JNIEnv*, jclass, jobject, jint, jdoubleArray, jdoubleArray);

static jsize JNICALL length(JNIEnv*, jarray a) { return static_cast<jsize>(reinterpret_cast<Header*>(a)->size()); }
static void JNICALL readDoubles(JNIEnv*, jdoubleArray a, jsize start, jsize n, double* out) {
    std::copy_n(reinterpret_cast<Header*>(a)->data() + start, n, out);
}
static void JNICALL writeDoubles(JNIEnv*, jdoubleArray a, jsize start, jsize n, const double* in) {
    std::copy_n(in, n, reinterpret_cast<Header*>(a)->data() + start);
}
static void check(bool okay, const char* message) { if (!okay) throw std::runtime_error(message); }

struct Chart {
    int width = 673, height = 451, stride = width * 4 + 12;
    Image pixels = Image(height * stride, 193);
    Chart() {
        for (int y = 0; y < height; ++y) for (int x = 0; x < width; ++x) {
            auto* p = &pixels[y * stride + 4 * x];
            const int pattern = (((x + y / 6) / 10) % 2) * 67 + ((y / 17) % 7) * 6;
            int noise = ((x * 73 + y * 103 + x * y) % 17) - 8;
            p[0] = 56 + pattern + noise;
            p[1] = 77 + pattern - noise;
            p[2] = 29 + pattern + 2 * noise;
            p[3] = static_cast<uint8_t>(x + y);
        }
    }
    HostBitmap bitmap(Image& pixels) const {
        return {pixels.data(), uint32_t(width), uint32_t(height), uint32_t(stride)};
    }
    void expectMono(JNIEnv* env, Image colour) const {
        Image original = colour;
        auto b = bitmap(colour);
        check(Java_com_particlesdevs_photoncamera_m10r_M10RJpegNative_monochrome(
                env, nullptr, reinterpret_cast<jobject>(&b)) == 0, "monochrome JNI failed");
        for (int y = 0; y < height; ++y) {
            for (int x = 0; x < width; ++x) {
                auto i = y * stride + x * 4;
                int grey = (1224 * original[i] + 2403 * original[i+1] + 469 * original[i+2] + 2048) / 4096;
                check(colour[i] == grey && colour[i+1] == grey && colour[i+2] == grey, "grey projection");
                check(colour[i+3] == original[i+3], "alpha");
            }
            auto padding = y * stride + width * 4;
            check(std::equal(original.begin()+padding, original.begin()+(y+1)*stride, colour.begin()+padding), "stride");
        }
    }
};

int main(int argc, char** argv) {
    if (argc != 2) return 2;
    void* baseline = dlopen(argv[1], RTLD_NOW | RTLD_LOCAL);
    if (!baseline) throw std::runtime_error(dlerror());
    auto previous = reinterpret_cast<Standard>(dlsym(baseline,
            "Java_com_particlesdevs_photoncamera_m10r_M10RNativeRenderer_nativeDetailPass4A"));
    check(previous != nullptr, "previous JNI entry");
    JNINativeInterface_ table{};
    table.GetArrayLength = length;
    table.GetDoubleArrayRegion = readDoubles;
    table.SetDoubleArrayRegion = writeDoubles;
    JNIEnv_ env{&table};
    Chart chart;
    Header options{1,1,2,.8,.5,1.5,6,2,1.5,3,1.75,4,64};
    auto args = reinterpret_cast<jdoubleArray>(&options);
    for (auto band : {std::array<int,3>{160,160,256}, {400,128,205}, {1000,80,128}}) {
        const int iso = band[0];
        Image reference = chart.pixels;
        auto refBitmap = chart.bitmap(reference);
        Header refStats(144);
        auto n = previous(&env, nullptr, reinterpret_cast<jobject>(&refBitmap), iso, args,
                reinterpret_cast<jdoubleArray>(&refStats));
        check(n > 0 && refStats[2] != 0, "chart must exercise both edge and noise stages");
        Image low;
        long long standardDistance = 0;
        for (int word : {0, band[1], band[2]}) {
            Image result = chart.pixels;
            auto b = chart.bitmap(result);
            Header stats(144);
            auto affected = Java_com_particlesdevs_photoncamera_m10r_M10RJpegNative_detail(
                    &env, nullptr, reinterpret_cast<jobject>(&b), iso, word, args, reinterpret_cast<jdoubleArray>(&stats));
            check(affected >= 0 && stats[1] == refStats[1] && stats[2] == refStats[2], "retained noise treatment");
            if (word == 0) {
                low = result;
                check(affected == 0 && result != chart.pixels, "low keeps noise reduction with edge disabled");
            } else {
                long long distance = 0;
                for (size_t i = 0; i < result.size(); ++i) distance += std::abs(int(result[i])-int(low[i]));
                if (word == band[1]) {
                    check(result == reference && affected == n && distance > 0, "Standard pixel parity with main");
                    standardDistance = distance;
                } else {
                    check(distance > standardDistance && result != reference, "High increases edge response");
                    std::printf("ISO %d: Standard/High absolute changes from Low = %lld/%lld\n",
                            iso, standardDistance, distance);
                }
            }
            chart.expectMono(&env, result);
        }
    }
    for (int grey : {0, 1, 64, 128, 254, 255}) {
        Image flat(chart.pixels.size(), static_cast<uint8_t>(grey));
        chart.expectMono(&env, flat);
    }
    dlclose(baseline);
}
