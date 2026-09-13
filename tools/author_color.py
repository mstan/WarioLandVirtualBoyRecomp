"""Author color IDs from private native source captures, never package game bitmaps.

Capture identities/pose bounds label artwork offline. The runtime only consumes
CHR fingerprints and unflipped 8x8 material masks, independent of screen position.
"""
import argparse
from collections import defaultdict, Counter
import json
import hashlib
from pathlib import Path
import struct
from player_catalog import poses, texels

ROOT = Path(__file__).resolve().parents[1]


def fingerprint(data):
    value=2166136261
    for b in data:value=((value^b)*16777619)&0xffffffff
    return value


def gameplay(state):
    return any(w['words'][0]&0xc00f==0xc009 and w['words'][3]==208 and w['words'][7:9]==[383,15] for w in state['worlds'])


def player_ink(x,y,w,h,raw):
    if h<26:return 1 if raw==3 else 3
    if h<40:
        if y<h*.25:return 2
        if y<h*.60:return 1 if raw==3 and y>h*.40 else 4
        if y>h*.89:return 7
        return 1 if raw==3 else 3
    if y<h*.20:return 2
    if y<h*.55:
        return 1 if raw==3 and y>h*.42 else 4
    if y>h*.92:return 7
    if y<h*.76 and raw==3:return 1
    if y<h*.65:return 2
    return 3


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--captures',type=Path,nargs='+',required=True)
    p.add_argument('--out',type=Path,default=ROOT/'mods/color/materials.txt')
    args=p.parse_args()
    masks={};votes=defaultdict(lambda:defaultdict(Counter));banks={}
    def uniform(map_id,kind,h,ink):masks.setdefault((map_id,kind,h),[ink]*64)
    captures=0
    for corpus in args.captures:
        for directory in sorted(corpus.iterdir()):
            if not (directory/'state.json').is_file():continue
            state=json.loads((directory/'state.json').read_text());is_game=gameplay(state)
            chars=(directory/'chr.bin').read_bytes()
            if is_game:
                wram=(directory/'wram.bin').read_bytes()
                form='small' if wram[0x1003] else 'normal'
                bank=wram[0x10d8:0x28d8]
                banks.setdefault(form,{})[hashlib.sha256(bank).digest()]=bank
                # Loaded environment bank. Paired maps have independent CHR flips,
                # while stable content identities follow the same material.
                for tile in range(1024,2048):
                    h=fingerprint(chars[tile*16:tile*16+16])
                    for map_id,ink in ((0,7),(1,7),(2,13),(3,13),(4,7)):
                        uniform(map_id,0,h,ink)
                    uniform(10,0,h,9) # Rotating spiked hazards, including affine replay.
                for tile in range(64,1024):
                    h=fingerprint(chars[tile*16:tile*16+16])
                    uniform(255,3,h,8 if tile<192 else 10 if tile<512 else 6)
            for eye in (0,1):
                path=directory/f'eye-{eye}.src'
                if not path.is_file():continue
                sources=list(struct.iter_unpack('<IHHHBBBBBB',path.read_bytes()[24:]))
                player=[(i%384,i//384)for i,s in enumerate(sources)if is_game and s[7]==3 and s[3]<64 and s[8]]
                if player:
                    x0=min(x for x,y in player);y0=min(y for x,y in player)
                    w=max(x for x,y in player)-x0+1;h=max(y for x,y in player)-y0+1
                for i,s in enumerate(sources):
                    tile_hash,x,y,tile,u,v,map_id,kind,raw,world=s
                    if not raw or not world or kind>3:continue
                    category=3 if kind==3 else 0
                    key=(map_id,category,tile_hash)
                    ink=1
                    if is_game:
                        if kind==3 and tile<64 and player:
                            ink=player_ink(i%384-x0,i//384-y0,w,h,raw)
                            votes[key][v*8+u][ink]+=1
                            continue
                        if map_id==9:
                            if x<24:ink=2
                            elif 56<=x<88:ink=11
                            elif 112<=x<144 or 256<=x<304:ink=2
                            uniform(map_id,category,tile_hash,ink)
                        continue
                    label=state['label']
                    if label in ('title-screen','title-animation'):
                        ink={0:1,2:2,3:3,4:8,5:7,6:6,7:8,8:5,9:7}.get(map_id,2)
                        if kind==3:ink=4 if tile<640 else 2
                    elif label=='opening-scene':
                        ink={0:8,1:7,2:8,3:5}.get(map_id,4)
                    elif label=='opening-cutscene':
                        ink={0:7,2:13,5:14}.get(map_id,4)
                    elif label=='brightness-and-pause-options':ink=2 if kind==3 and tile<64 else 1
                    uniform(map_id,category,tile_hash,ink)
            captures+=1
    catalog=defaultdict(lambda:defaultdict(Counter));pose_count=0
    rom=(ROOT/'roms/wario_land.vb').read_bytes()
    for offset,form,indices,eyes in poses(rom):
        if form not in banks:continue
        for bank in banks[form].values():
            for rows in eyes:
                pixels=texels(bank,indices,rows)
                if not pixels:continue
                x0=min(p[0]for p in pixels);y0=min(p[1]for p in pixels)
                w=max(p[0]for p in pixels)-x0+1;h=max(p[1]for p in pixels)-y0+1
                for x,y,tile,u,v,raw in pixels:
                    key=(255,3,fingerprint(tile))
                    catalog[key][v*8+u][player_ink(x-x0,y-y0,w,h,raw)]+=1
        pose_count+=1
    for key,values in catalog.items():
        mask=masks.setdefault(key,[1]*64)
        for at,choices in values.items():mask[at]=choices.most_common(1)[0][0]
    for key,values in votes.items():
        mask=masks.setdefault(key,[1]*64)
        for at,choices in values.items():mask[at]=choices.most_common(1)[0][0]
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(''.join(f'{m} {k} {h:08x} '+''.join(f'{ink:x}'for ink in mask)+'\n' for (m,k,h),mask in sorted(masks.items())),newline='\n')
    print(f'Authored {len(masks)} materials, {len(catalog)} player tiles from {pose_count} paired-eye catalog poses, and {captures} captures')


if __name__=='__main__':main()
