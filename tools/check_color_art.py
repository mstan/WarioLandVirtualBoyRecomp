"""Check declared artwork colors in actual native renderer captures."""
import argparse
from collections import Counter
import json
from pathlib import Path
import struct
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--renders', type=Path, required=True)
    p.add_argument('--spec', type=Path, default=ROOT/'tests/torch-bat-colors.json')
    p.add_argument('--palette', type=Path, default=ROOT/'mods/color/palette.txt')
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    palette = {name: bytes.fromhex(rgb) for _, rgb, name in
               (line.split() for line in args.palette.read_text().splitlines())}
    report = {'passed': False, 'checks': []}
    try:
        for rule in json.loads(args.spec.read_text()):
            for eye in (0, 1):
                stem = args.renders/f"{rule['frame']:06d}-{eye}"
                image = Image.open(stem.with_name(stem.name+'-color.png')).convert('RGB')
                data = stem.with_suffix('.src').read_bytes()
                assert data[:8] == b'VBSRC001'
                assert struct.unpack_from('<II', data, 8) == image.size
                assert len(data) == 24 + image.width * image.height * 16
                counts = Counter()
                for i, (rgb, source) in enumerate(zip(image.get_flattened_data(), struct.iter_unpack('<IHHHBBBBBB', data[24:]))):
                    _, x, y, tile, u, v, map_id, kind, raw, world = source
                    if not max(rgb) or not world or kind != rule['kind'] or map_id not in rule['maps']: continue
                    if 'tiles' in rule and tile not in rule['tiles']: continue
                    if 'source_y' in rule and not rule['source_y'][0] <= y < rule['source_y'][1]: continue
                    matches = [name for name in rule['allowed'] if tuple(c*max(rgb)//max(palette[name]) for c in palette[name]) == rgb]
                    assert matches, f"{rule['name']} eye {eye}, pixel ({i%image.width},{i//image.width}): unexpected RGB {rgb}"
                    counts[matches[0]] += 1
                assert sum(counts.values()) >= rule.get('minimum_pixels', 1), f"{rule['name']}: artwork absent"
                for name, minimum in rule.get('minimum_colors', {}).items():
                    assert counts[name] >= minimum, f"{rule['name']} eye {eye}: {name} absent or insufficient"
                report['checks'].append({'name': rule['name'], 'frame': rule['frame'], 'eye': eye, 'colors': dict(counts)})
        report['passed'] = True
    except Exception as exc:
        report['error'] = str(exc)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report, indent=2))
    return 0 if report['passed'] else 1


if __name__ == '__main__': raise SystemExit(main())
