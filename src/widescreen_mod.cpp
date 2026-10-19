#include "viewport.h"
#include "mod_runtime.h"
#include "memory.h"
#include "cpu_state.h"
#include "stub_abort.h"
#include "v810_interpreter.h"
#include <array>
#include <algorithm>
#include <cstdint>
#include <cstring>

namespace {
constexpr unsigned Magic = 0x574c5631;
struct Layer {
    uint32_t layout, cells;
    uint16_t columns, rows, data_offset, data_size;
    uint8_t unit, valid;
};
struct Snapshot {
    uint32_t magic;
    Layer layers[16];
    uint8_t data[VB_VIEWPORT_MAX_EXTRA - sizeof(uint32_t) - sizeof(Layer) * 16];
};
static_assert(sizeof(Snapshot) <= VB_VIEWPORT_MAX_EXTRA);
std::array<uint32_t, 16> descriptors{};
bool expanded_entities = false;
const uint8_t* bytes(uint32_t address, unsigned count);

struct Bound { uint32_t pc;uint16_t word;unsigned reg,comparison;int value,direction; };
// Original camera-relative entity visibility and lifetime checks. Exact
// opcode guards prevent unrelated 384/400/416 constants from being edited.
static const Bound entity_bounds[]={
    {0xfff82956,0x8c06,11,VB_BRANCH_LT,384,1},
    {0xfff82962,0x9e06,11,VB_BRANCH_GT,0,-1},
    {0xfff527f8,0x9e06,7,VB_BRANCH_GT,-32,-1},
    {0xfff52804,0x8c06,7,VB_BRANCH_LT,416,1},
    {0xfff52956,0x9e06,7,VB_BRANCH_GT,-32,-1},
    {0xfff52962,0x8c06,7,VB_BRANCH_LT,416,1},
    {0xfff5a16a,0x9c06,22,VB_BRANCH_GE,-16,-1},
    {0xfff5a176,0x8e06,22,VB_BRANCH_LE,400,1},
    {0xfff5a314,0x9e06,21,VB_BRANCH_GT,-32,-1},
    {0xfff5a320,0x8c06,21,VB_BRANCH_LT,416,1},
    {0xfff5a360,0x9e06,21,VB_BRANCH_GT,-32,-1},
    {0xfff5a36c,0x8c06,21,VB_BRANCH_LT,416,1},
    {0xfff5a874,0x9e06,11,VB_BRANCH_GT,-32,-1},
    {0xfff5a880,0x8c06,11,VB_BRANCH_LT,416,1},
    {0xfff5a8f2,0x9e06,11,VB_BRANCH_GT,-32,-1},
    {0xfff5a8fe,0x8c06,11,VB_BRANCH_LT,416,1},
    {0xfff725d8,0x9c06,10,VB_BRANCH_GE,-32,-1},
    {0xfff725f6,0x9e06,10,VB_BRANCH_GT,416,1},
    {0xfffb2e4a,0x8e06,6,VB_BRANCH_LE,400,1},
    {0xfffb2e52,0x8c06,6,VB_BRANCH_LT,-16,-1},
    {0xfffb2fce,0x8e06,6,VB_BRANCH_LE,400,1},
    {0xfffb2fd6,0x8c06,6,VB_BRANCH_LT,-16,-1},
};
bool entity_guards_checked=false;

void reset_entities() { expanded_entities=false;entity_guards_checked=false;vb_branch_rules_reset(); }
void entity_frame() {
    // Activation precedes cartridge installation. Validate the actual words
    // once the ROM exists and before any widened gameplay rule is enabled.
    if(expanded_entities && !entity_guards_checked && vb_rom_size()) {
        for(const auto& b:entity_bounds) {
            const auto* source=bytes(b.pc,2);
            if(!source || (unsigned(source[0])|(unsigned(source[1])<<8))!=b.word)
                vb_stub_abort_simple("Wario entity-bound instruction guard failed",b.pc);
        }
        entity_guards_checked=true;
    }
    const auto* ram=vb_wram_data();
    const unsigned scene=unsigned(ram[0xb96c]) | (unsigned(ram[0xb96d])<<8);
    vb_branch_rules_enable(expanded_entities && entity_guards_checked && scene>=67 && scene<=328);
}
void extend_entities(unsigned width) {
    const int extra=int(width)-384;
    vb_branch_rules_reset();
    for(const auto& b:entity_bounds) {
        if(!vb_branch_rule_add(b.pc,b.word,b.reg,b.comparison,b.value+b.direction*extra))
            vb_stub_abort_simple("Wario entity-bound instruction guard failed",b.pc);
    }
    expanded_entities=true;entity_frame();
}

const uint8_t* bytes(uint32_t address, unsigned count) {
    const unsigned physical = address & VB_PHYS_MASK;
    if ((physical >> 24) == 7) {
        const unsigned length = vb_rom_size();
        if (!length) return nullptr;
        const unsigned offset = physical % length;
        return offset <= length && count <= length - offset ? vb_rom_data() + offset : nullptr;
    }
    if ((physical >> 24) == 5) {
        const unsigned offset = physical & 65535;
        return count <= 65536 - offset ? vb_wram_data() + offset : nullptr;
    }
    return nullptr;
}
unsigned word(const uint8_t* p) { return p[0] | (unsigned(p[1]) << 8); }
uint32_t dword(const uint8_t* p) { return word(p) | (uint32_t(word(p + 2)) << 16); }
void replace_descriptor(uint32_t from, uint32_t to) {
    for (auto& descriptor : descriptors) if (descriptor == from) descriptor = to;
}
uint32_t observe(const CPUState* cpu, uint32_t address, uint32_t, unsigned) {
    const uint32_t pc = cpu->pc & 0x1fffff;
    // Native stage setup supplies descriptors and matching 24-byte world rows.
    if (pc == 0x1555f2) {
        descriptors.fill(0);
        const unsigned count = cpu->gpr[6];
        const auto* worlds = count <= 16 ? bytes(cpu->gpr[7], count * 24) : nullptr;
        const auto* layers = count <= 16 ? bytes(cpu->gpr[8], count * 40) : nullptr;
        if (worlds && layers) for (unsigned i = 0; i < count; ++i)
            descriptors[word(worlds + i * 24) & 15] = cpu->gpr[8] + i * 40;
    }
    // Observe the native mutable-map copies, including paired eye descriptors.
    if (pc == 0x1556e4) replace_descriptor(cpu->gpr[11], address);
    if (pc == 0x15573c) replace_descriptor(cpu->gpr[12], address);
    if (pc == 0x1558c8) replace_descriptor(cpu->gpr[6], address);
    // Streaming entry points retain their original descriptor argument here.
    if (pc == 0x155ca4 || pc == 0x155d8e || pc == 0x155e6e || pc == 0x155f54) {
        const unsigned map = cpu->gpr[6];
        if (map < descriptors.size() && bytes(cpu->gpr[9], 40)) descriptors[map] = cpu->gpr[9];
    }
    return 0;
}
void capture(uint8_t* destination, unsigned size) {
    if (size != sizeof(Snapshot)) return;
    auto* result = reinterpret_cast<Snapshot*>(destination);
    std::memset(result, 0, sizeof(*result));
    result->magic = Magic;
    unsigned used = 0;
    for (unsigned i = 0; i < descriptors.size(); ++i) {
        const auto* d = bytes(descriptors[i], 40);
        if (!d) continue;
        const int mode = int(int8_t(d[0]));
        const unsigned unit = mode < 0 ? -mode : mode;
        if (unit != 2 && unit != 4) continue;
        auto& layer = result->layers[i];
        layer.layout = dword(d + 4); layer.cells = dword(d + 8);
        layer.columns = word(d + 12); layer.rows = word(d + 14); layer.unit = unit;
        const unsigned length = unsigned(layer.columns) * layer.rows;
        const auto* layout = length ? bytes(layer.layout, length) : nullptr;
        if (!layout || !bytes(layer.cells, 256 * unit * unit * 2) || (layer.cells & VB_PHYS_MASK) >> 24 != 7) continue;
        if (((layer.layout & VB_PHYS_MASK) >> 24) == 5) {
            if (length > sizeof(result->data) - used) continue;
            layer.data_offset = used; layer.data_size = length;
            std::memcpy(result->data + used, layout, length); used += length;
        }
        layer.valid = 1;
    }
}
struct OutsideContext { const Snapshot* snapshot; unsigned map; } contexts[32];
int outside_cell(int x, int y, uint16_t* cell, void* opaque) {
    const auto& context = *static_cast<OutsideContext*>(opaque);
    const auto& layer = context.snapshot->layers[context.map];
    if (!layer.valid || x < 0 || y < 0) return 0;
    const unsigned tx = unsigned(x) / 8, ty = unsigned(y) / 8, unit = layer.unit;
    if (tx >= unsigned(layer.columns) * unit || ty >= unsigned(layer.rows) * unit) return 0;
    const auto* layout = layer.data_size ? context.snapshot->data + layer.data_offset
        : bytes(layer.layout, unsigned(layer.columns) * layer.rows);
    if (!layout) return 0;
    const unsigned block = layout[(ty / unit) * layer.columns + tx / unit];
    const auto* original = bytes(layer.cells + 2 * (block * unit * unit + (ty % unit) * unit + tx % unit), 2);
    if (!original) return 0;
    *cell = word(original); return 1;
}
int classify(const VbViewportScene* scene, void*) {
    if (scene->extra_size != sizeof(Snapshot)) return 0;
    const auto* snapshot = reinterpret_cast<const Snapshot*>(scene->extra);
    if (snapshot->magic != Magic) return 0;
    bool hud = false, terrain = false;
    for (int i = 31; i >= 0; --i) {
        const auto* w = scene->worlds + i * 16;
        if (w[0] & 64) break;
        if (!(w[0] & 0xc000)) continue;
        if ((w[0] & 0x300f) == 9 && w[3] == 208 && w[7] == 383 && w[8] == 15) hud = true;
        const unsigned map = w[0] & 15;
        if (!(w[0] & 0x3000) && map < 9 && w[7] >= 383) {
            if (!snapshot->layers[map].valid) return 0;
            terrain = true;
        }
    }
    return hud && terrain;
}
void arrange(const VbViewportScene* scene, int, int width, VbViewportLayout* layout, void*) {
    const auto* snapshot = reinterpret_cast<const Snapshot*>(scene->extra);
    const int margin = (width - 384) / 2;
    layout->unwrapped_object_coordinates=1;
    // Keep the expanded camera inside the original level. Native game camera
    // and entity behavior remain untouched; only the presentation origin moves.
    for (int i = 31; i >= 0; --i) {
        const auto* w = scene->worlds + i * 16;
        if (w[0] & 64) break;
        if (!(w[0] & 0xc000) || (w[0] & 0x3000) || (w[0] & 15) != 0) continue;
        const auto& layer = snapshot->layers[0];
        const int extent = int(layer.columns) * layer.unit * 8;
        const int camera = int16_t(w[4]);
        const int origin = extent >= width ? std::clamp(camera - margin, 0, extent - width) : (extent - width) / 2;
        layout->camera_shift_x = camera - margin - origin;
        break;
    }
    for (int i = 31; i >= 0; --i) {
        const auto* w = scene->worlds + i * 16;
        if (w[0] & 64) break;
        if (!(w[0] & 0xc000) || (w[0] & 0x3000)) continue;
        const unsigned map = w[0] & 15;
        if (map < 9 && w[7] >= 383 && snapshot->layers[map].valid) {
            contexts[i] = {snapshot, map};
            layout->worlds[i].outside_cell = outside_cell;
            layout->worlds[i].outside_cell_context = contexts + i;
        }
        if (map == 9 && w[3] == 208 && w[7] == 383 && w[8] == 15)
            layout->worlds[i] = {208, 224, 192, 256, -margin-layout->camera_shift_x,
                                 -layout->camera_shift_x, margin-layout->camera_shift_x};
    }
}
void activate() {
    char aspect[32];
    if (!vb_mod_option("aspect", aspect, sizeof(aspect))) vb_stub_abort_simple("Wario aspect option unavailable", 0);
    const unsigned n = !std::strcmp(aspect, "32:9") ? 32 : !std::strcmp(aspect, "21:9") ? 21 : 16;
    if(!vb_mod_register_frame_callback(entity_frame))
        vb_stub_abort_simple("Wario entity frame policy registration failed",0);
    // Fixed simulation bounds: adaptive covers its supported maximum rather
    // than making guest activation depend on a local host-window resize.
    extend_entities(!std::strcmp(aspect,"adaptive") ? VB_VIEWPORT_MAX_WIDTH : ((224*n/9)&~1u));
    if (!vb_viewport_register("wario-land.adaptive-view", n, 9, !std::strcmp(aspect, "adaptive"), classify, arrange, nullptr))
        vb_stub_abort_simple("Wario viewport registration failed", 0);
}
VB_MOD_CONSTRUCTOR(register_widescreen) {
    if(!vb_mod_register_reset_callback(reset_entities))
        vb_stub_abort_simple("Wario entity-bound policy registration failed",0);
    vb_viewport_track();
    if (!vb_viewport_track_extra(sizeof(Snapshot), capture) || !vb_memory_register_write_observer(observe))
        vb_stub_abort_simple("Wario presentation capture registration failed", 0);
    vb_mod_register_exclusive_plugin("wario-land.adaptive-view", "video.viewport", activate);
}
}
