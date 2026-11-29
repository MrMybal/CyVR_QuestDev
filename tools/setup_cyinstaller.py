"""Import an explicitly supplied, hash-pinned CyInstaller toolchain (build-time only)."""
from pathlib import Path
import argparse
import hashlib
import json
import shutil

ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT / '.cyinstaller/engine.lock.json'
DESTINATION = ROOT / 'build/toolchain' / ('cyinstaller-' + json.loads(LOCK.read_text())['sourceRevision'][:12])


def verify_engine(directory):
    pinned = json.loads(LOCK.read_text(encoding='utf-8'))
    for name, expected in pinned['files'].items():
        path = directory / name
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise RuntimeError('CyInstaller toolchain does not match engine.lock.json: ' + name)
    return directory / 'cyinstall.exe'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True, help='Directory containing the trusted CLI and matching UI')
    args = parser.parse_args()
    source = args.source.resolve()
    verify_engine(source)
    DESTINATION.mkdir(parents=True, exist_ok=True)
    for name in json.loads(LOCK.read_text())['files']:
        if source / name != DESTINATION / name:
            shutil.copyfile(source / name, DESTINATION / name)
    print(verify_engine(DESTINATION))


if __name__ == '__main__':
    main()
