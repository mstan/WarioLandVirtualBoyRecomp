"""Check cartridge-created battery data across clean exits and fresh processes."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

p = argparse.ArgumentParser(description=__doc__)
for name in ('framework', 'exe', 'rom', 'route', 'out'):
    p.add_argument('--' + name, type=Path, required=True)
p.add_argument('--port', type=int, default=4798)
args = p.parse_args()
out = args.out.resolve()
out.mkdir(parents=True, exist_ok=False)
sys.path.insert(0, str(args.framework.resolve() / 'tools'))
from cosim import Runner

save = out / 'wario-land.sav'
report = {'passed': False, 'checks': [],
          'rom_sha256': hashlib.sha256(args.rom.read_bytes()).hexdigest(),
          'exe_sha256': hashlib.sha256(args.exe.read_bytes()).hexdigest()}
try:
    with Runner(args.exe, args.rom, 'hybrid', args.port, out / 'create',
                extra=['--save', str(save)]) as runner:
        assert runner.memory(0x06000000) == bytes(65536)
        for segment in json.loads(args.route.read_text()):
            runner.client.command('set_input', pad=segment.get('pad', 0))
            runner.client.run_frames(segment['frames'], timeout=60)
        battery = runner.memory(0x06000000)
        assert battery != bytes(65536), 'Route produced no battery data'
        report['execution'] = runner.client.command('execution_stats')
        assert not report['execution']['stopped']
        runner.client.command('screenshot', path=(out / 'before-exit.png').as_posix())
    assert save.read_bytes() == battery, 'Clean exit did not publish exact SRAM'
    assert not save.with_suffix('.sav.tmp').exists()
    report['checks'].append('Cartridge-created SRAM published byte-for-byte on clean exit')
    report['save_sha256'] = hashlib.sha256(battery).hexdigest()
    report['nonzero_bytes'] = sum(byte != 0 for byte in battery)
    with Runner(args.exe, args.rom, 'hybrid', args.port, out / 'reload',
                extra=['--save', str(save)]) as runner:
        assert runner.memory(0x06000000) == battery, 'Fresh process loaded different bytes'
        report['checks'].append('Fresh process loads exact 64 KiB battery file before execution')
        runner.client.run_frames(600, timeout=60)
        runner.client.command('screenshot', path=(out / 'reloaded-boot.png').as_posix())
        after = runner.memory(0x06000000)
    assert save.read_bytes() == after
    report['checks'].append('Boot with existing battery data and second clean save succeed')
    report['passed'] = True
except Exception as exc:
    report['error'] = repr(exc)
(out / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report, indent=2))
raise SystemExit(0 if report['passed'] else 1)
