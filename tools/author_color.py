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


def flight_ink(x,y,raw,eye):
    """Authored regions in the original paired title maps, before presentation.

    Both maps contain the complete airplane at source (88,72), 192x144.
    The right-eye drawing places the pilot about three texels farther right.
    These regions become CHR/UV masks; the runtime never sees coordinates.
    """
    x-=3*eye
    if 143<=x<163 and 111<=y<143:return 1 # Raised glove.
    if 155<=x<192 and 94<=y<119:return 2 # Cap and brim.
    if 157<=x<193 and 115<=y<139:return 1 if raw==3 and y>=126 else 4
    if 154<=x<187 and 137<=y<158:return 2 if x<163 else 3 # Shirt/overalls.
    if y>=170:return 9 # Undercarriage floats.
    if y>=151 and (x<175 or x>=205):return 2 # Wings.
    if 187<=x<224 and 114<=y<161:return 9 if x>=209 else 12 # Engine/cowling.
    return 12 # Red fuselage.


def menu_ink(x,y):
    """Material regions in the original menu map, compiled into tile masks."""
    if y<112:
        if 48<=y<72 and any(abs(x-center)<8 for center in (88,152,216,296)):return 9
        return 15 if y<48 else 7 # Carved arches and warm masonry.
    if y<128:return 7 # Stone floor.
    if 128<=y<144:return 10 # Navigation arrows.
    if 148<=y<168 and 88<=x<200:return 2 # Brightness label.
    if 196<=y<216 and 88<=x<200:return 5 # Automatic-pause label.
    return 9 # Metal control surrounds; native black stays transparent.


def detail_materials(directory,chars,active,is_game,votes):
    def tile_vote(map_id,kind,tile,u,v,ink):
        votes[map_id,kind,fingerprint(tile)][v*8+u][ink]+=1
    menu=any(w[0]&15 in (0,1) and w[3]==112 and w[7:9]==[383,15] for w in active)
    if menu:
        dram=(directory/'dram.bin').read_bytes()
        for eye in (0,1):
            for cy in range(28):
                for cx in range(48):
                    cell=struct.unpack_from('<H',dram,eye*8192+2*(cy*64+cx))[0]
                    tile=chars[(cell&2047)*16:(cell&2047)*16+16]
                    for dy in range(8):
                        v=dy^(7 if cell&0x1000 else 0)
                        row=struct.unpack_from('<H',tile,v*2)[0]
                        for dx in range(8):
                            u=dx^(7 if cell&0x2000 else 0)
                            if row>>(u*2)&3:tile_vote(eye,0,tile,u,v,menu_ink(cx*8+dx,cy*8+dy))
        # All three original two-tile flame poses, including frames not sampled
        # by a screenshot: red edge, orange body and yellow hot center.
        for index in (1053,1054,1055,1069,1070,1071):
            tile=chars[index*16:index*16+16]
            for v,row in enumerate(struct.unpack('<8H',tile)):
                for u in range(8):
                    raw=row>>(u*2)&3
                    if raw:tile_vote(255,3,tile,u,v,(0,12,10,2)[raw])
        for eye in (0,1):
            path=directory/f'eye-{eye}.src'
            if not path.exists():continue
            for i,s in enumerate(struct.iter_unpack('<IHHHBBBBBB',path.read_bytes()[24:])):
                h,x,y,t,u,v,m,k,raw,world=s
                if k!=3 or not raw or t<1024 or i//384>=40:continue
                ink=(15 if raw==3 else 14) if i//384<24 else (2 if raw==3 else 7)
                votes[m,3,h][v*8+u][ink]+=1
    # The first-stage bat has four paired wing poses in two rows of its bank;
    # its body straddles the old broad tile-range color boundaries.
    if is_game and fingerprint(chars[110*16:111*16])==0x2558ae1c:
        for index in (110,111,126,127,*range(232,240),*range(248,256)):
            tile=chars[index*16:index*16+16]
            for v,row in enumerate(struct.unpack('<8H',tile)):
                for u in range(8):
                    raw=row>>(u*2)&3
                    if raw:tile_vote(255,3,tile,u,v,(2 if index<128 else 11) if raw==3 else 3)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--captures',type=Path,nargs='+',required=True)
    p.add_argument('--out',type=Path,default=ROOT/'mods/color/materials.txt')
    args=p.parse_args()
    masks={};votes=defaultdict(lambda:defaultdict(Counter));banks={};flight_votes=defaultdict(lambda:defaultdict(Counter));enemy_votes=defaultdict(lambda:defaultdict(Counter))
    detail_votes=defaultdict(lambda:defaultdict(Counter))
    def uniform(map_id,kind,h,ink):masks.setdefault((map_id,kind,h),[ink]*64)
    captures=0
    for corpus in args.captures:
        for directory in sorted(corpus.iterdir()):
            if not (directory/'state.json').is_file():continue
            state=json.loads((directory/'state.json').read_text());is_game=gameplay(state)
            chars=(directory/'chr.bin').read_bytes()
            active=[w['words'] for w in state['worlds'] if w['words'][0]&0xc000]
            flight=any(w[0]&0x80 and w[0]&15 in (0,1) and w[7:9]==[191,143] for w in active)
            dram=(directory/'dram.bin').read_bytes()
            hat_cell=struct.unpack_from('<H',dram,2*(13*64+21))[0]&2047
            # At frame 1470 the old plane world survives while CHR already holds
            # menu bricks. Verify the pilot's original hat before authoring the
            # whole map, or those bricks inherit the plane's red fuselage mask.
            flight=flight and fingerprint(chars[hat_cell*16:hat_cell*16+16])==0x13b7d0ab
            detail_materials(directory,chars,active,is_game,detail_votes)
            if flight:
                # Include obscured texels and both stereo drawings, rather than
                # only the one displayed animation frame that prompted the fix.
                dram=(directory/'dram.bin').read_bytes()
                for eye in (0,1):
                    for y in range(72,216):
                        for x in range(88,280):
                            cell=struct.unpack_from('<H',dram,eye*8192+2*(y//8*64+x//8))[0]
                            tile=chars[(cell&2047)*16:(cell&2047)*16+16]
                            u=(x&7)^(7 if cell&0x2000 else 0);v=(y&7)^(7 if cell&0x1000 else 0)
                            raw=struct.unpack_from('<H',tile,v*2)[0]>>(u*2)&3
                            if raw:flight_votes[eye,0,fingerprint(tile)][v*8+u][flight_ink(x,y,raw,eye)]+=1
            if is_game:
                wram=(directory/'wram.bin').read_bytes()
                form='small' if wram[0x1003] else 'normal'
                bank=wram[0x10d8:0x28d8]
                banks.setdefault(form,{})[hashlib.sha256(bank).digest()]=bank
                # Loaded environment bank. Paired maps have independent CHR flips,
                # while stable content identities follow the same material.
                interior=any(w[0]&15 in (7,8) for w in active)
                terrain=((0,15),(1,7),(2,7),(3,15),(4,15),(5,7),(6,14),(7,6),(8,6)) if interior else ((0,7),(1,7),(2,15),(3,15),(4,7))
                for tile in range(1024,2048):
                    h=fingerprint(chars[tile*16:tile*16+16])
                    for map_id,ink in terrain:
                        uniform(map_id,0,h,ink)
                    uniform(10,0,h,9) # Rotating spiked hazards, including affine replay.
                for tile in range(64,1024):
                    h=fingerprint(chars[tile*16:tile*16+16])
                    uniform(255,3,h,8 if tile<192 else 10 if tile<512 else 6)
            for eye in (0,1):
                path=directory/f'eye-{eye}.src'
                if not path.is_file():continue
                sources=list(struct.iter_unpack('<IHHHBBBBBB',path.read_bytes()[24:]))
                # The first interior's walking enemy occupies CHR 640..703.
                # Captured poses author its face, feet and teal body separately.
                enemy=[(i%384,i//384) for i,s in enumerate(sources) if is_game and s[7]==3 and 640<=s[3]<704 and s[8]]
                if enemy:
                    ex=min(x for x,y in enemy);ey=min(y for x,y in enemy)
                    ew=max(x for x,y in enemy)-ex+1;eh=max(y for x,y in enemy)-ey+1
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
                        if kind==3 and 640<=tile<704 and enemy:
                            dx=i%384-ex;dy=i//384-ey
                            ink=10 if dy>eh*.83 else 2 if dx<ew*.48 and eh*.35<dy<eh*.65 else 1 if raw==3 and eh*.20<dy<eh*.4 else 6
                            enemy_votes[key][v*8+u][ink]+=1
                            continue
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
                    label=state['label'].split('-sample-')[0]
                    if label in ('title-screen','title-animation'):
                        ink={0:1,2:2,3:3,4:8,5:7,6:6,7:8,8:5,9:7}.get(map_id,2)
                        if kind==3:ink=9 if world==19 else 1 # Animated propeller / copyright.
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
    for key,values in flight_votes.items():
        mask=masks.setdefault(key,[1]*64)
        for at,choices in values.items():mask[at]=choices.most_common(1)[0][0]
    for key,values in enemy_votes.items():
        mask=masks.setdefault(key,[6]*64)
        for at,choices in values.items():mask[at]=choices.most_common(1)[0][0]
    for key,values in detail_votes.items():
        mask=masks.setdefault(key,[1]*64)
        for at,choices in values.items():mask[at]=choices.most_common(1)[0][0]
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(''.join(f'{m} {k} {h:08x} '+''.join(f'{ink:x}'for ink in mask)+'\n' for (m,k,h),mask in sorted(masks.items())),newline='\n')
    print(f'Authored {len(masks)} materials, {len(catalog)} player tiles from {pose_count} paired-eye catalog poses, and {captures} captures')


if __name__=='__main__':main()
