"""Capture private native artwork and source identities for presentation authoring."""
import argparse
from collections import Counter
import json
from pathlib import Path
import struct
import sys

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]


def atlas(chars, directory):
    words = struct.unpack('<16384H', chars)
    for bank in range(4):
        sheet = Image.new('RGB', (16 * 40, 32 * 46), '#202630')
        draw = ImageDraw.Draw(sheet)
        for n in range(512):
            tile = bank * 512 + n
            x, y = n % 16 * 40, n // 16 * 46
            draw.text((x, y), str(tile), fill='white')
            for v in range(8):
                for u in range(8):
                    raw = words[tile * 8 + v] >> (u * 2) & 3
                    draw.rectangle((x+u*4,y+12+v*4,x+u*4+3,y+12+v*4+3), fill=(raw*85,)*3)
        sheet.save(directory / f'chr-{bank}.png')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--framework', type=Path, default=ROOT / 'vbrecomp')
    p.add_argument('--exe', type=Path, default=ROOT / 'build-enhanced/vbrecomp/runtime/WarioLandVirtualBoyRecomp.exe')
    p.add_argument('--rom', type=Path, default=ROOT / 'roms/wario_land.vb')
    p.add_argument('--route', type=Path, default=ROOT / 'tests/gameplay-route.json')
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--port', type=int, default=5110)
    p.add_argument('--atlas', action='store_true')
    p.add_argument('--no-sources', action='store_true')
    p.add_argument('--interval', type=int, default=0, help='Also capture gameplay animation at this frame interval')
    args = p.parse_args()
    out = args.out.resolve(); out.mkdir(parents=True, exist_ok=False)
    sys.path.insert(0, str(args.framework.resolve() / 'tools'))
    from cosim import Runner
    report = []
    with Runner(args.exe, args.rom, 'native', args.port, out / 'runner') as r:
        r.client.socket.settimeout(None)
        route = []
        elapsed = 0
        for step in json.loads(args.route.read_text()):
            remaining = step['frames']
            if args.interval > 0 and elapsed >= 2120:
                while remaining:
                    count = min(args.interval, remaining)
                    route.append({**step, 'frames': count, 'label': step.get('label', 'animation')})
                    remaining -= count
            else: route.append(step)
            elapsed += step['frames']
        for step in route:
            r.client.command('set_input', pad=step.get('pad', 0))
            frame = r.client.run_frames(step['frames'], timeout=60)
            label = step.get('capture_label', step.get('label'))
            if not label: continue
            directory = out / f'{frame:06d}'; directory.mkdir()
            chars = r.memory(0x78000, 32768)
            dram = r.memory(0x20000, 131072)
            (directory / 'chr.bin').write_bytes(chars)
            (directory / 'dram.bin').write_bytes(dram)
            (directory / 'wram.bin').write_bytes(r.memory(0x05000000))
            worlds = []
            for index in range(31, -1, -1):
                w = struct.unpack_from('<16H', dram, 0x1d800 + index * 32)
                worlds.append({'index': index, 'words': list(w)})
                if w[0] & 64: break
            state = {'frame': frame, 'label': label, 'worlds': worlds,
                     'vip': r.client.command('vip_state'), 'sources': []}
            for eye in (0, 1):
                r.client.command('screenshot', eye=eye, path=(directory / f'eye-{eye}.png').as_posix())
                if not args.no_sources:
                    source = directory / f'eye-{eye}.src'
                    r.client.command('source_dump', eye=eye, path=source.as_posix())
                    records = struct.iter_unpack('<IHHHBBBBBB', source.read_bytes()[24:])
                    counts = Counter((s[7], s[6], s[9]) for s in records if s[8])
                    state['sources'].append([{'kind': k, 'map': m, 'world': w, 'pixels': n}
                                             for (k, m, w), n in counts.most_common()])
            (directory / 'state.json').write_text(json.dumps(state, indent=2)+'\n')
            if args.atlas: atlas(chars, directory)
            report.append(state)
            print(frame, label, flush=True)
        report.append({'execution': r.client.command('execution_stats')})
    (out / 'report.json').write_text(json.dumps(report, indent=2)+'\n')


if __name__ == '__main__':
    main()
