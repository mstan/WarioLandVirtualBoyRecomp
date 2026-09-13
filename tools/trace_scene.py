"""Capture native streaming-map writers and their original caller state."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--port', type=int, default=5112)
    p.add_argument('--pc', type=lambda s: int(s,0))
    p.add_argument('--background', action='store_true')
    args=p.parse_args(); out=args.out.resolve(); out.mkdir(parents=True,exist_ok=False)
    sys.path.insert(0,str(ROOT/'vbrecomp/tools'))
    from cosim import Runner
    with Runner(ROOT/'build-enhanced/vbrecomp/runtime/WarioLandVirtualBoyRecomp.exe',ROOT/'roms/wario_land.vb','native',args.port,out/'runner') as r:
        for step in json.loads((ROOT/'tests/gameplay-route.json').read_text())[:17]:
            r.client.command('set_input',pad=step.get('pad',0)); r.client.run_frames(step['frames'],timeout=60)
        r.client.command('wtrace_reset')
        r.client.command('set_input',pad=256)
        if args.pc:
            r.client.command('breakpoint',pc=args.pc)
            r.client.command('continue')
            import time
            for _ in range(1000):
                state=r.client.command('get_registers')
                if int(str(state['pc']),0)==args.pc:
                    regs=[int(s,0) for s in state['gpr']]
                    if not args.background or (regs[6] < 5 if args.pc==0xfffbea22 else 0x20000 <= regs[14] < 0x2a000): break
                    r.client.command('step',count=1)
                    r.client.command('continue')
                time.sleep(.01)
            else: raise TimeoutError('Breakpoint not reached')
            (out/'cpu.json').write_text(json.dumps(state,indent=2)+'\n')
            (out/'wram.bin').write_bytes(r.memory(0x05000000))
            print(json.dumps(state,indent=2))
        else:
            r.client.run_frames(100,timeout=60)
        traces={}
        for name,lo,hi in [('maps',0x20000,0x2a000),('worlds',0x3d800,0x3dc00),('objects',0x3e000,0x40000),('chars',0x78000,0x7a000)]:
            rows=[];seq=0
            while True:
                result=r.client.command('wtrace_dump',addr_min=lo,addr_max=hi-1,from_seq=seq,limit=4096)
                rows.extend(result['entries'])
                if len(result['entries'])<4096: break
                seq=result['entries'][-1]['seq']+1
            traces[name]=rows
            print(name,Counter(e['pc'] for e in rows).most_common(20),flush=True)
        (out/'traces.json').write_text(json.dumps(traces,indent=2)+'\n')


if __name__=='__main__':main()
