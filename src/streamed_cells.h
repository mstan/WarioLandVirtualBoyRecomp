#ifndef WARIO_STREAMED_CELLS_H
#define WARIO_STREAMED_CELLS_H
#include <cstdint>

namespace wario_view {
/* A render-call view of captured layout bytes and immutable cartridge cells.
 * Resolve and validate the complete arrays once, then sample without guest
 * bus reads. Never retain these pointers across an arrange/restore/reload. */
struct Cells {
    const uint8_t* layout{};
    const uint8_t* cells{};
    unsigned columns{}, rows{}, unit{};
    int sample(int x, int y, uint16_t* out) const {
        if (!layout || !cells || (unit != 2 && unit != 4) || x < 0 || y < 0) return 0;
        const unsigned tx=unsigned(x)/8, ty=unsigned(y)/8;
        if (tx>=columns*unit || ty>=rows*unit) return 0;
        const unsigned block=layout[(ty/unit)*columns+tx/unit];
        const unsigned offset=2*(block*unit*unit+(ty%unit)*unit+tx%unit);
        *out=uint16_t(cells[offset] | (unsigned(cells[offset+1])<<8));
        return 1;
    }
};
}
#endif
