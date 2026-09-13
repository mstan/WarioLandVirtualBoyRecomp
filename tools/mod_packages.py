"""Resolve this source revision's independently versioned built packages."""
from pathlib import Path
import tomllib

ROOT = Path(__file__).resolve().parents[1]


def package_path(exe, name):
    manifest = tomllib.loads((ROOT / 'mods' / name / 'manifest.toml').read_text())
    return Path(exe).resolve().parent / f"{manifest['id']}-{manifest['version']}.vbmod"
