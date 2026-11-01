#include "renderer.h"
#include "viewport.h"
#include "mod_runtime.h"
#include "material_colors.h"
#include <algorithm>
#include <array>
#include <fstream>
#include <string>
#include <unordered_map>

namespace {
using wario_color::Mask;
using wario_color::key;
std::array<uint32_t, 16> palette{};
std::unordered_map<uint64_t, Mask> materials;
wario_color::PreparedColors prepared;
void render(const VbRenderFrame* frame, uint32_t* out, void*) {
    prepared.render(frame, out, materials);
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
    prepared.rebuild(palette);
    vb_renderer_register_local_pixels("wario-land.full-color", render, nullptr);
}
VB_MOD_CONSTRUCTOR(register_color) {
    vb_renderer_track_texels();
    vb_mod_register_exclusive_plugin("wario-land.full-color", "video.renderer", activate);
}
}
