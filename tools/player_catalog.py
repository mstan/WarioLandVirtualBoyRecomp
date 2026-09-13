"""Decode Wario's original paired-eye sprite descriptors for offline authoring.

FFF31092 gathers CHR from the decompressed bank at WRAM 10D8 using a ROM list
of tile indices. That list follows two (dy, dx, cell) OAM templates, terminated
by cell FFFF. The resulting per-frame tiles are copied by FFF3102C. Capture
validation checks these identities against the actual CHR/OAM pointers.
"""
import struct


def poses(rom):
    for offset in range(0x113e00, 0x12a600, 2):
        count = struct.unpack_from('<H', rom, offset)[0]
        if not 4 <= count <= 64: continue
        span = (count + 1) * 4
        if rom[offset-2:offset] != b'\xff\xff' or rom[offset-span-2:offset-span] != b'\xff\xff': continue
        indices = struct.unpack_from(f'<{count}H', rom, offset + 2)
        form = 'small' if offset >= 0x124000 else 'normal'
        if max(indices) >= (144 if form == 'small' else 384): continue
        eyes = [list(struct.iter_unpack('<bbH', rom[offset-2*span+eye*span:offset-2*span+eye*span+count*4])) for eye in (0,1)]
        if any((cell & 2047) >= count or not (-80 <= x <= 80 and -100 <= y <= 32)
               for rows in eyes for y,x,cell in rows): continue
        yield offset, form, indices, eyes


def texels(bank, indices, rows):
    result=[]
    for y,x,cell in rows:
        tile=bank[indices[cell & 2047]*16:(indices[cell & 2047]+1)*16]
        for v,word in enumerate(struct.unpack('<8H',tile)):
            for u in range(8):
                raw=word>>(u*2)&3
                if raw:
                    dx=x+(7-u if cell & 0x2000 else u)
                    dy=y+(7-v if cell & 0x1000 else v)
                    result.append((dx,dy,tile,u,v,raw))
    return result
