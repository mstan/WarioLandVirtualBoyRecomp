#include "material_colors.h"
#include <cassert>
#include <cstdio>
#include <vector>
using namespace wario_color;
int main() {
    const unsigned count = 65536;
    std::array<uint32_t, 16> palette{};
    Materials materials;
    std::vector<uint32_t> stock(count), expected(count), actual(count);
    std::vector<VbSourceTexel> sources(count);
    PreparedColors prepared;
    for (unsigned round = 0; round < 3; ++round) {
        materials.clear();
        for (unsigned ink = 0; ink < 16; ++ink) palette[ink] = ink == 7 ? 0 : (ink * 0x18397b + round * 0x8713) & 0xffffff;
        for (unsigned id = 0; id < 640; ++id) {
            Mask mask{};
            for (unsigned i = 0; i < 64; ++i) mask[i] = (id + i + round) & 15;
            materials[key(id & 15, id & 3, id * 0x313 + round)] = mask;
        }
        for (unsigned i = 0; i < count; ++i) {
            unsigned id = i % 1024;
            sources[i] = {id * 0x313 + round, 0, 0, (uint16_t)(i % 2048),
                (uint8_t)(i & 7), (uint8_t)((i >> 3) & 7), (uint8_t)(id & 15),
                (uint8_t)(id & 3), 1, (uint8_t)(i % 13 ? 1 : 0)};
            unsigned light = i & 255;
            stock[i] = 0xff000000 | (light << 16) | (i & 65535);
        }
        expected = actual = stock;
        VbRenderFrame frame{0, 0, stock.data(), nullptr, nullptr, sources.data(), 256, 256};
        prepared.rebuild(palette);
        prepared.render(&frame, actual.data(), materials);
        for (unsigned i = 0; i < count; ++i) {
            unsigned light = stock[i] >> 16 & 255;
            if (!light) continue;
            auto& s = sources[i]; unsigned ink = 1;
            if (s.world && s.kind <= 3) {
                auto found = materials.find(key(s.map, s.kind, s.tile_hash));
                if (found != materials.end() && found->second[s.v * 8 + s.u]) ink = found->second[s.v * 8 + s.u];
            }
            unsigned rgb = palette[ink], r = rgb >> 16 & 255, g = rgb >> 8 & 255, b = rgb & 255;
            unsigned peak = std::max({r, g, b});
            if (peak) expected[i] = 0xff000000 | ((r * light / peak) << 16) | ((g * light / peak) << 8) | (b * light / peak);
        }
        assert(actual == expected);
        // Reused CHR slots and changing fingerprints must not retain old masks.
        sources[37].tile_hash ^= 0x40000000;
        actual = stock;
        prepared.render(&frame, actual.data(), materials);
        unsigned r = palette[1] >> 16 & 255, g = palette[1] >> 8 & 255, b = palette[1] & 255;
        unsigned peak = std::max({r, g, b});
        assert(actual[37] == (0xff000000 | ((r * 37 / peak) << 16) | ((g * 37 / peak) << 8) | (b * 37 / peak)));
    }
    puts("PASS: 196608 material/color comparisons; all intensities, fallback, collisions, slot reuse and package reload");
}
