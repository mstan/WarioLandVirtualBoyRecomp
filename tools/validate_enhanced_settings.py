"""Verify default-off mods, independent selections, persistence, and saved SRAM."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import tomllib
from PIL import Image
from mod_packages import package_path

ROOT=Path(__file__).resolve().parents[1]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--exe',type=Path,default=ROOT/'build-enhanced/vbrecomp/runtime/WarioLandVirtualBoyRecomp.exe')
    p.add_argument('--framework',type=Path,default=ROOT/'vbrecomp')
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--port',type=int,default=5140)
    args=p.parse_args();out=args.out.resolve();out.mkdir(parents=True,exist_ok=False)
    sys.path.insert(0,str(args.framework.resolve()/'tools'))
    from cosim import Runner,compare_snapshots
    rom=ROOT/'roms/wario_land.vb';profile=out/'profile'
    install=[]
    for name in ('color','widescreen'):
        install+=['--install-mod',str(package_path(args.exe,name))]
    phases=[('default-off',install,384,False),
            ('both-32',['--enable-mod','wario-land-color:color','--enable-mod','wario-land-widescreen:widescreen',
                        '--set-mod-option','wario-land-widescreen:widescreen:aspect=32:9'],796,True),
            ('persisted-32',[],796,True),
            ('color-only',['--disable-mod','wario-land-widescreen:widescreen'],384,True),
            ('wide-only-16',['--disable-mod','wario-land-color:color','--enable-mod','wario-land-widescreen:widescreen',
                             '--set-mod-option','wario-land-widescreen:widescreen:aspect=16:9'],398,False),
            ('both-off',['--disable-mod','wario-land-widescreen:widescreen'],384,False),
            ('persisted-off',[],384,False)]
    report={'passed':False,'runtime_sha256':hashlib.sha256(args.exe.read_bytes()).hexdigest(),'phases':[]}
    native=None;original=None
    try:
        for phase,actions,width,color in phases:
            with Runner(args.exe,rom,'native',args.port,profile,extra=actions)as r:
                for step in json.loads((ROOT/'tests/gameplay-route.json').read_text())[:17]:
                    r.client.command('set_input',pad=step.get('pad',0));r.client.run_frames(step['frames'],timeout=60)
                state=r.client.command('viewport_state');assert state['width']==width,(phase,state)
                snap=r.snapshot(2120,'cpu,wram,sram,vram,vip,devices,video,video_right,audio'.split(','))
                if native is None:native=snap
                else:assert not compare_snapshots(native,snap),phase
                path=out/(phase+'.png');r.client.command('screenshot',presented=1,path=path.as_posix())
                image=Image.open(path).convert('RGB');pixels=list(image.get_flattened_data())
                assert any(g or b for _,g,b in pixels)==color,(phase,'color selection')
                if phase=='default-off':original=image.tobytes()
                elif width==384 and not color:assert image.tobytes()==original
                execution=r.client.command('execution_stats')
                assert not execution['interpreted'] and not execution['fallback'] and not execution['stopped']
            saved=tomllib.loads((profile/'mods/state.toml').read_text())
            report['phases'].append({'phase':phase,'viewport':state,'color':color,'settings':saved,'execution':execution})
            print(phase,'passed',flush=True)
        # A fresh enabled profile creates its own cartridge save, then a new
        # process must load precisely those bytes before executing an instruction.
        save_profile=out/'battery-profile';save_profile.mkdir();save=save_profile/'battery.sav'
        on=install+phases[1][1]
        with Runner(args.exe,rom,'native',args.port,save_profile,extra=on+['--save',str(save)])as r:
            for step in json.loads((ROOT/'tests/gameplay-route.json').read_text()):
                r.client.command('set_input',pad=step.get('pad',0));r.client.run_frames(step['frames'],timeout=60)
            final=r.memory(0x06000000)
            assert any(final)
        assert len(final)==65536 and save.read_bytes()==final
        with Runner(args.exe,rom,'native',args.port,save_profile,extra=['--save',str(save)])as r:
            assert r.memory(0x06000000)==final
            assert r.client.command('viewport_state')['active']
        assert save.read_bytes()==final
        report['save_sha256']=hashlib.sha256(final).hexdigest()
        report['passed']=True
    except Exception as exc:report['error']=repr(exc)
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'passed':report['passed'],'error':report.get('error')}))
    return 0 if report['passed']else 1


if __name__=='__main__':raise SystemExit(main())
