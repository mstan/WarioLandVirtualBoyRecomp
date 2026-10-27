#include "streamed_cells.h"
#include <array>
#include <cassert>
#include <cstdio>

int main() {
    std::array<uint8_t,8192> cells{};
    std::array<uint8_t,256> layout{};
    for(unsigned i=0;i<cells.size();++i)cells[i]=uint8_t(i*37+(i>>4));
    for(unsigned i=0;i<layout.size();++i)layout[i]=uint8_t(i*53);
    unsigned comparisons=0;
    for(unsigned unit:{2u,4u}) for(unsigned columns:{1u,7u,16u}) for(unsigned rows:{1u,5u,16u}) {
        wario_view::Cells view{layout.data(),cells.data(),columns,rows,unit};
        for(int y=-9;y<int(rows*unit*8)+9;++y)for(int x=-9;x<int(columns*unit*8)+9;++x) {
            uint16_t actual=0xdead,expected=0xdead;
            // Original scalar rule, independently expressed from block/cell coordinates.
            const bool valid=x>=0 && y>=0 && unsigned(x)<columns*unit*8 && unsigned(y)<rows*unit*8;
            if(valid) {
                const unsigned bx=unsigned(x)/(unit*8),by=unsigned(y)/(unit*8);
                const unsigned block=layout[by*columns+bx];
                const unsigned local=(unsigned(y)/8%unit)*unit+unsigned(x)/8%unit;
                const unsigned at=(block*unit*unit+local)*2;
                expected=uint16_t(cells[at]+unsigned(cells[at+1])*256);
            }
            assert(bool(view.sample(x,y,&actual))==valid && actual==expected);++comparisons;
        }
        // Each new render view sees changed captured layouts and live cartridge bytes.
        cells[0]^=255;layout[0]=0;
        uint16_t result=0;assert(view.sample(0,0,&result));
        assert(result==uint16_t(cells[0]+unsigned(cells[1])*256));
    }
    uint16_t result=123;
    assert(!wario_view::Cells{}.sample(0,0,&result) && result==123);
    std::printf("%u streamed-cell scalar comparisons passed\n",comparisons);
}
