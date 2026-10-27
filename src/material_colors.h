#pragma once
#include "renderer.h"
#include <algorithm>
#include <array>
#include <cstdint>
#include <unordered_map>

namespace wario_color {
using Mask = std::array<uint8_t, 64>;
using Materials = std::unordered_map<uint64_t, Mask>;
inline uint64_t key(unsigned map, unsigned kind, uint32_t hash) {
    return hash | (uint64_t(map) << 32) | (uint64_t(kind == 3 ? 3 : 0) << 40);
}

/* Host-only acceleration. Content keys include map, kind and the captured CHR
 * fingerprint, so slot reuse and state loads cannot keep stale tile colors.
 * Rebuild only after loading immutable package data; no pointer survives that.
 */
class PreparedColors {
    struct Entry { uint64_t key = 0; const Mask* mask = nullptr; bool valid = false; };
    std::array<Entry, 4096> cache{};
    std::array<std::array<uint32_t, 256>, 16> shades{};
    std::array<bool, 16> visible{};
public:
    void rebuild(const std::array<uint32_t, 16>& palette) {
        cache = {};
        for (unsigned ink = 0; ink < palette.size(); ++ink) {
            unsigned r = palette[ink] >> 16 & 255, g = palette[ink] >> 8 & 255, b = palette[ink] & 255;
            unsigned peak = std::max({r, g, b});
            visible[ink] = peak != 0;
            for (unsigned light = 0; light < 256; ++light)
                shades[ink][light] = peak ? 0xff000000u | ((r * light / peak) << 16)
                    | ((g * light / peak) << 8) | (b * light / peak) : 0;
        }
    }
    void render(const VbRenderFrame* frame, uint32_t* out, const Materials& materials) {
        if (!frame->sources) return;
        for (unsigned i = 0; i < unsigned(frame->width * frame->height); ++i) {
            unsigned light = frame->stock_argb[i] >> 16 & 255;
            if (!light) continue;
            const auto& s = frame->sources[i];
            unsigned ink = 1;
            if (s.world && s.kind <= 3) {
                uint64_t k = key(s.map, s.kind, s.tile_hash);
                auto& entry = cache[(k ^ (k >> 32)) & (cache.size() - 1)];
                if (!entry.valid || entry.key != k) {
                    auto found = materials.find(k);
                    entry = {k, found == materials.end() ? nullptr : &found->second, true};
                }
                if (entry.mask) {
                    unsigned value = (*entry.mask)[s.v * 8 + s.u];
                    if (value) ink = value;
                }
            }
            if (visible[ink]) out[i] = shades[ink][light];
        }
    }
};
}
