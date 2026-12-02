// Build with -std=c++17 -O3 -ffp-contract=off -fno-fast-math -pthread and -I app/src/main/cpp.
#include "m10rToneCache3I.h"
#include <array>
#include <cstdint>
#include <cstdio>
#include <thread>

using m10r_tonecache3i::Cache;
constexpr uint32_t rgbMask = 0xffffffu;

int main() {
    Cache writer, reader;
    for (uint32_t rgb = 0; rgb <= rgbMask; ++rgb) {
        const uint32_t reference = m10r_toneencode3i::apply(0xff000000u | rgb) & rgbMask;
        const uint32_t alpha = (rgb * 37u) << 24;
        if (writer.apply(rgb) != reference || reader.apply(alpha | rgb) != (alpha | reference)) {
            std::fprintf(stderr, "RGB or alpha mismatch at %06x\n", rgb);
            return 1;
        }
    }
    constexpr uint64_t colours = 1u << 24;
    if (writer.hits + writer.misses != colours || reader.hits != colours || reader.misses != 0) return 1;

    // All sixteen distinct RGB keys map to one slot. Race readers and writers on that slot.
    constexpr uint32_t inverse = 9121617u;
    static_assert(((2654435761u * inverse) & rgbMask) == 1u);
    std::array<uint32_t, 16> inputs{}, expected{};
    for (uint32_t i = 0; i < inputs.size(); ++i) {
        inputs[i] = ((0x543210u + i) * inverse) & rgbMask;
        expected[i] = m10r_toneencode3i::apply(inputs[i]);
    }
    constexpr unsigned iterations = 100000;
    std::array<std::thread, 4> threads;
    std::array<bool, 4> passed{};
    for (unsigned i = 0; i < threads.size(); ++i) {
        threads[i] = std::thread([&, i] {
            Cache cache;
            for (unsigned step = 0; step < iterations; ++step) {
                const unsigned index = (step + i * 3) % inputs.size();
                const uint32_t alpha = (step + i) << 24;
                if (cache.apply(alpha | inputs[index]) != (alpha | expected[index])) return;
            }
            passed[i] = cache.hits + cache.misses == iterations;
        });
    }
    for (auto& thread : threads) thread.join();
    for (bool result : passed) if (!result) return 1;
    std::printf("All %llu RGB values matched on both alpha paths. %u colliding concurrent lookups passed.\n",
                static_cast<unsigned long long>(colours), unsigned(iterations * threads.size()));
}
