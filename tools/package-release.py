"""Package committed production sources and their non-system DLL dependencies."""
import argparse
import sys
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import tomllib
import zipfile

ROOT = Path(__file__).resolve().parents[1]
p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--build', type=Path, default=ROOT / 'build-release')
p.add_argument('--framework', type=Path, default=ROOT / 'vbrecomp')
p.add_argument('--ui', type=Path, default=ROOT / 'recomp-ui')
p.add_argument('--toolchain', type=Path, default=Path('C:/msys64/mingw64/bin'))
p.add_argument('--out', type=Path, default=ROOT / 'dist')
p.add_argument('--review', action='store_true', help='Package a qualified review build with local diagnostic tools')
p.add_argument('--git', default='C:/Program Files/Git/cmd/git.exe')
args = p.parse_args()
args.build = args.build.resolve()
args.framework = args.framework.resolve()
args.ui = args.ui.resolve()
args.out = args.out.resolve()
args.out.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(args.framework / 'tools'))
from release_common import validate_cache, validate_sources, verify_members, staging, copy_dll_closure, dependency_notices, archive_stage
cache = (args.build / 'CMakeCache.txt').read_text()
validate_cache(cache, [('WARIO_LAND_UI', 'ON'), ('VBRECOMP_DEBUG_TOOLS', 'ON' if args.review else 'OFF'), ('VBRECOMP_CPUHOOK', 'OFF')], [('CMAKE_HOME_DIRECTORY', ROOT), ('VBRECOMP_ROOT', args.framework), ('RECOMP_UI_ROOT', args.ui)])

def git(path, *command):
    return subprocess.check_output([args.git, '-C', str(path), *command], text=True).strip()

validate_sources(ROOT, [('vbrecomp', args.framework), ('recomp-ui', args.ui)], args.git)

exe = args.build / 'vbrecomp/runtime/WarioLandVirtualBoyRecomp.exe'
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
info = {'version': (ROOT / 'VERSION').read_text().strip(),
        'game_commit': git(ROOT, 'rev-parse', 'HEAD'),
        'framework_commit': git(args.framework, 'rev-parse', 'HEAD'),
        'ui_commit': git(args.ui, 'rev-parse', 'HEAD'),
        'configuration': ('Review, native dispatch, local diagnostic tools, CPU trace disabled' if args.review
                          else 'Release, native dispatch, TCP/CPU trace disabled'),
        'executable_sha256': sha(exe),
        'default_internal_resolution': 4,
        'stock_presentation': True}

# Ship the same optional data packages used by the qualified enhanced build.
# Validate source contents and defaults before copying any package into a release.
packages = []
package_defaults = {}
for directory in sorted((ROOT / 'mods').iterdir()):
    if not directory.is_dir():
        continue
    manifest = tomllib.loads((directory / 'manifest.toml').read_text(encoding='utf-8'))
    if any(feature.get('default_enabled', False) and feature['id'] != 'widescreen' for feature in manifest['feature']):
        raise SystemExit('Bundled enhancements must remain opt-in')
    package = args.build / 'mod-packages' / f"{manifest['id']}-{manifest['version']}.vbmod"
    expected = {path.relative_to(directory).as_posix(): path
                for path in directory.rglob('*') if path.is_file()}
    verify_members(package, expected)
    packages.append(package)
    package_defaults[package.name] = any(f.get('default_enabled', False) for f in manifest['feature'])
info['optional_mods'] = [{'file': path.name, 'sha256': sha(path), 'default_enabled': package_defaults[path.name]}
                         for path in packages]

with staging(args.out, 'wario-land-release-') as stage:
    shutil.copy2(exe, stage / exe.name)
    shutil.copytree(exe.parent / 'assets', stage / 'assets')
    for package in packages:
        shutil.copy2(package, stage / package.name)
    for directory in sorted((ROOT / 'mods').iterdir()):
        manifest = tomllib.loads((directory / 'manifest.toml').read_text(encoding='utf-8'))
        if any(feature.get('default_enabled', False) for feature in manifest['feature']):
            shutil.copytree(directory, stage / 'mods/packages' / manifest['id'] / manifest['version'])
    licenses = stage / 'licenses'
    shutil.copytree(ROOT / 'assets/licenses', licenses)
    for source, dest in [(ROOT / 'LICENSE.md', 'project.txt'),
                         (args.framework / 'LICENSE', 'vbrecomp.txt'),
                         (args.ui / 'LICENSE', 'recomp-ui.txt'),
                         (args.framework / 'runtime/licenses/snes-mod-runtime.txt', 'snes-mod-runtime.txt'),
                         (args.ui / 'src/third_party/imgui/LICENSE.txt', 'imgui.txt'),
                         (args.framework / 'runtime/external/SDL2/COPYING.txt', 'SDL2.txt')]:
        shutil.copy2(source, licenses / dest)
    info['dlls'] = copy_dll_closure(exe, stage, args.toolchain)
    info['dependencies'] = dependency_notices(args.framework, stage, args.git)
    (stage / 'build-info.json').write_text(json.dumps(info, indent=2) + '\n')
    shutil.copy2(ROOT / 'README.md', stage / 'README.md')
    shutil.copytree(ROOT / 'docs', stage / 'docs')
    (stage / 'README.txt').write_text('Wario Land Recompiled ' + info['version'] + '\n\n'
        'Extract the entire ZIP. Run WarioLandVirtualBoyRecomp.exe, select your\n'
        'own extracted Wario Land .vb cartridge, and press Play. No ROM included.\n'
        'Stock red graphics and adaptive Fit to screen are the fresh defaults.\n'
        'Optional Full color and Adaptive widescreen packages are included.\n'
        'In Mods, install the included .vbmod files and enable the desired features.\n'
        'New settings default to 4x internal resolution; existing choices are preserved.\n'
        'Keyboard: arrows, WASD, X/Z, Q/E, Enter/Right Shift. Escape: settings.\n'
        'Keep vbrecomp.cfg, saves/ and mods/ when updating. See README.md.\n')
    archive = args.out / ('WarioLandVirtualBoyRecomp-review-windows-x64.zip' if args.review
                          else 'WarioLandVirtualBoyRecomp-windows-x64.zip')
    archive_stage(stage, archive, forbidden=('.vb', '.vboy', '.cfg', '.sav', '.src'))
(args.out / 'SHA256SUMS.txt').write_text(''.join(
    f'{sha(path)}  {path.name}\n' for path in (archive,)))
print(json.dumps({'archive': str(archive), 'bytes': archive.stat().st_size, **info}, indent=2))
