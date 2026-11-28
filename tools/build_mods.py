"""Build reproducible data-only enhancement packages for the shared launcher."""
import argparse
from pathlib import Path
import shutil
import tomllib
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--runtime', type=Path)
    args = p.parse_args(); args.out.mkdir(parents=True, exist_ok=True)
    for directory in sorted((ROOT / 'mods').iterdir()):
        manifest = tomllib.loads((directory / 'manifest.toml').read_text())
        package = args.out / f"{manifest['id']}-{manifest['version']}.vbmod"
        with zipfile.ZipFile(package, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
            for path in sorted(directory.rglob('*')):
                if not path.is_file(): continue
                info = zipfile.ZipInfo(path.relative_to(directory).as_posix(), (2026, 9, 13, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = 0o100644 << 16
                archive.writestr(info, path.read_bytes())
        if args.runtime:
            args.runtime.mkdir(parents=True, exist_ok=True)
            shutil.copy2(package, args.runtime / package.name)
            if any(feature.get('default_enabled', False) for feature in manifest['feature']):
                shutil.copytree(directory, args.runtime / 'mods/packages' / manifest['id'] / manifest['version'], dirs_exist_ok=True)
        print(package)


if __name__ == '__main__': main()
