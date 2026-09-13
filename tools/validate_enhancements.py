"""Check presentation enhancements against a separate stock native process."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--framework', type=Path, default=ROOT / 'vbrecomp')
    p.add_argument('--exe', type=Path, default=ROOT / 'build-enhanced/vbrecomp/runtime/WarioLandVirtualBoyRecomp.exe')
    p.add_argument('--baseline', type=Path, default=ROOT / 'build/vbrecomp/runtime/WarioLandVirtualBoyRecomp.exe')
    p.add_argument('--route', type=Path, default=ROOT / 'tests/gameplay-route.json')
    p.add_argument('--aspect', choices=('16:9', '21:9', '32:9', 'adaptive', 'off'), default='21:9')
    p.add_argument('--no-color', action='store_true')
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--port', type=int, default=5120)
    args=p.parse_args(); out=args.out.resolve();out.mkdir(parents=True,exist_ok=False)
    sys.path.insert(0,str(args.framework.resolve()/'tools'))
    from cosim import Runner, compare_snapshots
    rom=ROOT/'roms/wario_land.vb'
    wide=args.exe.resolve().parent/'wario-land-widescreen-0.1.0.vbmod'
    color=args.exe.resolve().parent/'wario-land-color-0.1.0.vbmod'
    extra=['--install-mod',str(wide),'--disable-mod' if args.aspect=='off' else '--enable-mod','wario-land-widescreen:widescreen']
    if args.aspect!='off':extra+=['--set-mod-option','wario-land-widescreen:widescreen:aspect='+args.aspect]
    if not args.no_color:extra+=['--install-mod',str(color),'--enable-mod','wario-land-color:color']
    report={'passed':False,'aspect':args.aspect,'color':not args.no_color,'runtime_sha256':sha(args.exe),
            'baseline_sha256':sha(args.baseline),'rom_sha256':sha(rom),'wide_sha256':sha(wide),
            'color_sha256':None if args.no_color else sha(color),'checkpoints':[]}
    planes='cpu,wram,sram,vram,vip,devices,video,video_right,audio'.split(',')
    materials={}
    for row in (ROOT/'mods/color/materials.txt').read_text().splitlines():
        m,k,h,mask=row.split();materials[int(m),int(k),int(h,16)]=[int(c,16)for c in mask]
    palette={int(n):tuple(bytes.fromhex(rgb))for n,rgb,name in
             (row.split()for row in (ROOT/'mods/color/palette.txt').read_text().splitlines())}
    try:
        with Runner(args.baseline,rom,'native',args.port,out/'baseline') as base, \
             Runner(args.exe,rom,'native',args.port+1,out/'enhanced',extra=extra) as view:
            for r in (base,view):r.client.socket.settimeout(60)
            if args.aspect=='adaptive':view.client.command('viewport_state',window_width=2100,window_height=900)
            frame=0
            for step in json.loads(args.route.read_text()):
                for r in (base,view):
                    r.client.command('set_input',pad=step.get('pad',0));r.client.run_frames(step['frames'],timeout=60)
                frame+=step['frames']
                if not step.get('label'):continue
                differences=compare_snapshots(base.snapshot(frame,planes),view.snapshot(frame,planes))
                assert not differences,(frame,differences)
                state=view.client.command('viewport_state');width=state['width'];margin=(width-384)//2
                eyes=[]
                for eye,plane in ((0,'video'),(1,'video_right')):
                    prefix=out/f'{frame:06}-{eye}'
                    native=Image.open(view.directory/f'frame-{frame}-{plane}.png').convert('RGB')
                    replay=prefix.with_name(prefix.name+'-replay.png')
                    view.client.command('screenshot',viewport_raw=1,width=384,eye=eye,path=replay.as_posix())
                    actual=Image.open(replay).convert('RGB')
                    assert native.tobytes()==actual.tobytes(),(frame,eye,'native replay differs')
                    raw=prefix.with_name(prefix.name+'-wide.png');rgb=prefix.with_name(prefix.name+'-color.png')
                    view.client.command('screenshot',viewport_raw=1,eye=eye,path=raw.as_posix())
                    view.client.command('screenshot',presented=1,eye=eye,path=rgb.as_posix())
                    source=prefix.with_suffix('.src');view.client.command('source_dump',presented=1,eye=eye,path=source.as_posix())
                    original=Image.open(raw).convert('RGB');colored=Image.open(rgb).convert('RGB')
                    assert original.size==colored.size==(width,224)
                    data=source.read_bytes()
                    assert data[:8]==b'VBSRC001' and struct.unpack_from('<II',data,8)==(width,224)
                    assert len(data)==24+width*224*16
                    records=struct.iter_unpack('<IHHHBBBBBB',data[24:])
                    visible=changed=edges=unmapped=0
                    for i,(a,b,s) in enumerate(zip(original.get_flattened_data(),colored.get_flattened_data(),records)):
                        assert max(a)==max(b),(frame,eye,i,'brightness changed')
                        if args.no_color:assert a==b
                        if max(a) and not args.no_color:
                            mask=materials.get((s[6],3 if s[7]==3 else 0,s[0])) if s[9] and s[7]<=3 else None
                            ink=mask[s[5]*8+s[4]] if mask else 1
                            c=palette[ink or 1]
                            assert b==tuple(v*max(a)//max(c)for v in c),(frame,eye,i,'source color differs')
                            unmapped+=mask is None
                        visible+=max(a)>0;changed+=a!=b
                        edges+=bool(max(a)) and (i%width<margin or i%width>=margin+384)
                    eyes.append({'eye':eye,'visible':visible,'colored_pixels':changed,'side_pixels':edges,'ivory_fallback':unmapped})
                report['checkpoints'].append({'frame':frame,'label':step['label'],'width':width,'eyes':eyes})
                print(frame,width,[e['side_pixels'] for e in eyes],flush=True)
            report['execution']=[r.client.command('execution_stats')for r in(base,view)]
            assert all(not e['fallback'] and not e['interpreted'] and not e['stopped']for e in report['execution'])
            if args.aspect!='off':assert any(c['width']>384 and all(e['side_pixels'] for e in c['eyes'])for c in report['checkpoints']),'No gameplay expansion'
            if not args.no_color:assert any(e['colored_pixels'] for c in report['checkpoints']for e in c['eyes']),'Color was not applied'
        report['passed']=True
    except Exception as exc:report['error']=repr(exc)
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'passed':report['passed'],'checkpoints':len(report['checkpoints']),'error':report.get('error')}))
    return 0 if report['passed'] else 1


if __name__=='__main__':raise SystemExit(main())
