"""Install selected enhancement packages and open the shared launcher."""
import argparse
from pathlib import Path
import subprocess
import tomllib
import zipfile
from mod_packages import package_path


def install_args(mods, package):
    with zipfile.ZipFile(package) as archive:
        manifest = tomllib.loads(archive.read('manifest.toml').decode())
        installed = mods / 'packages' / manifest['id'] / manifest['version']
        if not installed.exists(): return ['--install-mod', str(package)]
        for entry in archive.infolist():
            if entry.is_dir(): continue
            path = installed / entry.filename
            if not path.is_file() or path.read_bytes() != archive.read(entry):
                raise RuntimeError(f'{installed} has different development contents. Use a fresh -Profile directory.')
    return []


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--exe',type=Path,required=True)
    p.add_argument('--rom',type=Path)
    p.add_argument('--profile',type=Path)
    p.add_argument('--color',choices=('on','off'))
    p.add_argument('--widescreen',choices=('off','adaptive','16:9','21:9','32:9'))
    p.add_argument('--direct',action='store_true')
    args=p.parse_args();exe=args.exe.resolve()
    profile=(args.profile or exe.parent).resolve();profile.mkdir(parents=True,exist_ok=True)
    command=[str(exe),'--no-launcher' if args.direct else '--launcher',
             '--config',str(profile/'vbrecomp.cfg'),'--mods-dir',str(profile/'mods')]
    if args.rom:command+=['--rom',str(args.rom.resolve())]
    for name,selection in (('color',args.color),('widescreen',args.widescreen)):
        if selection is None:continue
        command+=install_args(profile/'mods',package_path(exe,name))
        command+=['--disable-mod' if selection=='off' else '--enable-mod',f'wario-land-{name}:{name}']
        if name=='widescreen' and selection!='off':
            command+=['--set-mod-option','wario-land-widescreen:widescreen:aspect='+selection]
    return subprocess.call(command,cwd=exe.parent)


if __name__=='__main__':raise SystemExit(main())
