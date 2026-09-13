#include "renderer.h"
#include "viewport.h"
#include "mod_runtime.h"
#include <algorithm>
#include <array>
#include <fstream>
#include <string>
#include <unordered_map>

namespace {
using Mask = std::array<uint8_t, 64>;
std::array<uint32_t, 16> palette{};
std::unordered_map<uint64_t, Mask> materials;
uint64_t key(unsigned map, unsigned kind, uint32_t hash) {
    return hash | (uint64_t(map) << 32) | (uint64_t(kind == 3 ? 3 : 0) << 40);
}
void render(const VbRenderFrame* frame, uint32_t* out, void*) {
    if (!frame->sources) return;
    for (unsigned i = 0; i < unsigned(frame->width * frame->height); ++i) {
        const unsigned light = frame->stock_argb[i] >> 16 & 255;
        if (!light) continue;
        const auto& s = frame->sources[i];
        unsigned ink = 1; // Readable ivory for artwork not individually authored.
        if (s.world && s.kind <= 3) {
            auto found = materials.find(key(s.map, s.kind, s.tile_hash));
            if (found != materials.end() && found->second[s.v * 8 + s.u]) ink = found->second[s.v * 8 + s.u];
        }
        const uint32_t rgb = palette[ink];
        const unsigned r = rgb >> 16 & 255, g = rgb >> 8 & 255, b = rgb & 255;
        const unsigned peak = std::max({r, g, b});
        if (!peak) continue;
        out[i] = 0xff000000u | ((r * light / peak) << 16) | ((g * light / peak) << 8) | (b * light / peak);
    }
}
void activate() {
    palette = {0xff0000, 0xfff8e7, 0xffdf38, 0xb56aff, 0xffbe8a, 0x72aaff, 0x60d9ba, 0xd8a06a,
               0x8fd36a, 0xbccde5, 0xffa14a, 0xff9bca, 0xff666b, 0xb4b4b0, 0x7589cc, 0xf4d58b};
    materials.clear();
    char path[1024];
    if (vb_mod_asset("palette.txt", path, sizeof(path))) {
        std::ifstream input(path); unsigned ink, rgb; std::string name;
        while (input >> std::dec >> ink >> std::hex >> rgb >> name)
            if (ink > 0 && ink < palette.size() && rgb <= 0xffffff) palette[ink] = rgb;
    }
    if (vb_mod_asset("materials.txt", path, sizeof(path))) {
        std::ifstream input(path); unsigned map, kind, hash; std::string mask;
        while (input >> std::dec >> map >> kind >> std::hex >> hash >> mask) {
            if (map > 255 || (kind != 0 && kind != 3) || mask.size() != 64) continue;
            Mask values{}; bool valid = true;
            for (unsigned i = 0; i < 64; ++i) {
                const char c = mask[i];
                const int ink = c >= '0' && c <= '9' ? c - '0' : c >= 'a' && c <= 'f' ? c - 'a' + 10 : -1;
                if (ink < 0) { valid = false; break; }
                values[i] = ink;
            }
            if (valid) materials[key(map, kind, hash)] = values;
        }
    }
    vb_renderer_register("wario-land.full-color", render, nullptr);
}
VB_MOD_CONSTRUCTOR(register_color) {
    vb_renderer_track_texels();
    vb_mod_register_exclusive_plugin("wario-land.full-color", "video.renderer", activate);
}
}
