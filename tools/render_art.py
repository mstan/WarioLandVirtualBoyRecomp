"""Render private captured VIP maps/OAM into an annotated authoring atlas."""
import argparse
import json
from pathlib import Path
import struct
from PIL import Image, ImageDraw


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('capture', type=Path)
    args = p.parse_args(); root = args.capture
    chars = struct.unpack('<16384H', (root / 'chr.bin').read_bytes())
    dram = (root / 'dram.bin').read_bytes()
    state = json.loads((root / 'state.json').read_text())
    maps = sorted({w['words'][0] & 15 for w in state['worlds'] if w['words'][0] & 0xc000 and (w['words'][0] >> 12 & 3) != 3})
    for m in maps:
        cells = struct.unpack_from('<4096H', dram, m * 8192)
        image = Image.new('RGB', (512, 512))
        for n, cell in enumerate(cells):
            for y in range(8):
                for x in range(8):
                    u, v = x ^ (7 if cell & 0x2000 else 0), y ^ (7 if cell & 0x1000 else 0)
                    raw = chars[(cell & 2047)*8+v] >> (u*2) & 3
                    image.putpixel((n % 64 * 8+x, n // 64 * 8+y), (raw * 85,)*3)
        image.save(root / f'map-{m}.png')
    objects = []
    for n in range(1024):
        o = struct.unpack_from('<4H', dram, 0x1e000+n*8)
        if not o[1] & 0xc000: continue
        x = (o[0] + 512) % 1024 - 512; y = o[2] & 255
        objects.append({'index': n, 'x': x, 'y': y, 'tile': o[3] & 2047, 'words': o})
    image = Image.new('RGB', (512, 256))
    for o in reversed(objects):
        cell = o['words'][3]
        for y in range(8):
            for x in range(8):
                u, v = x ^ (7 if cell & 0x2000 else 0), y ^ (7 if cell & 0x1000 else 0)
                raw = chars[(cell & 2047)*8+v] >> (u*2) & 3
                dx, dy = o['x']+x+64, (o['y']+y) & 255
                if raw and 0 <= dx < 512: image.putpixel((dx,dy), (raw*85,)*3)
    image.resize((1536,768),Image.Resampling.NEAREST).save(root/'objects.png')
    annotated = image.resize((2048,1024),Image.Resampling.NEAREST)
    draw = ImageDraw.Draw(annotated)
    for o in objects:
        x,y = (o['x']+64)*4, o['y']*4
        draw.rectangle((x,y,x+31,y+31),outline='#428686')
        draw.text((x,y),str(o['tile']),fill='#ff5577')
    annotated.save(root/'objects-labeled.png')
    (root/'objects.json').write_text(json.dumps(objects,indent=2)+'\n')
    print(json.dumps([{'w':w['index'],'hex':hex(w['words'][0]),'geom':w['words'][1:9]} for w in state['worlds']],indent=2))


if __name__ == '__main__': main()
