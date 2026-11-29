# Copyright (c) 2026 Cyberalien
# SPDX-License-Identifier: GPL-3.0-only
"""Produce installed and autonomous portable releases in CyInstaller GitHub mode."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import os
import shutil
import tempfile
from setup_cyinstaller import DESTINATION, verify_engine

ROOT = Path(__file__).resolve().parents[1]


def build(product, output, engine, previous=None, websetup=False):
    product, output = product.resolve(), output.resolve()
    if output.exists() and any(output.iterdir()):
        raise RuntimeError('Use a new release output directory; existing files are preserved')
    cli = verify_engine(engine.resolve())
    version = json.loads((product / 'RELEASE.json').read_text(encoding='utf-8'))['version']
    if version != (ROOT / 'VERSION').read_text(encoding='utf-8').strip():
        raise RuntimeError('Product version does not match installer sources')
    metadata = json.loads((product / 'UI-BUILD.json').read_text(encoding='utf-8'))
    if metadata.get('version') != version or hashlib.sha256((product / 'CyVR_QuestDev.exe').read_bytes()).hexdigest() != metadata['sha256']:
        raise RuntimeError('Rebuild and package the actual application version before generating the release')
    if not (product / 'Documentation/Documentation.html').is_file():
        raise RuntimeError('The complete manual must be included in the payload')
    policy = json.loads((ROOT / '.cyinstaller/cyinstaller.json').read_text(encoding='utf-8'))
    if policy.get('signing') != {'mode':'github'}:
        raise RuntimeError('This distribution requires explicit GitHub verification without signing keys')
    environment = {k:v for k,v in os.environ.items() if k.upper() not in {'CYINSTALLER_SIGNING_KEY','CYINSTALLER_ROTATE_FROM_KEY'}}
    # CyInstaller places its .work tree beside --out. A short system-temp tree
    # avoids deep build paths and repeated small-file I/O on the project drive.
    with tempfile.TemporaryDirectory(prefix='cq-release-') as temporary:
        scratch=Path(temporary).resolve()
        assert scratch.parent==Path(tempfile.gettempdir()).resolve() and scratch.name.startswith('cq-release-')
        shutil.copytree(product,scratch/'app')
        generated=scratch/'out'
        command = [str(cli), '--json', 'release', '--manifest', str(ROOT / '.cyinstaller/cyinstaller.json'),
                   '--changelog', str(ROOT / 'CHANGELOG.md'), '--app-dir', str(scratch/'app'), '--version', version,
                   '--platform', 'win-x64', '--out', str(generated)]
        if previous: command += ['--previous', str(previous.resolve())]
        if not websetup: command.append('--no-websetup')
        subprocess.run(command, cwd=ROOT, env=environment, check=True)
        update=json.loads((generated/'update.json').read_text(encoding='utf-8'))
        for asset in [*update['assets']['win-x64'].values(),update['manifest']]:
            file=(generated/asset['file']).resolve()
            if not file.is_relative_to(generated) or hashlib.sha256(file.read_bytes()).hexdigest()!=asset['sha256']:
                raise RuntimeError('Generated release asset hash mismatch')
        shutil.copytree(generated,output,dirs_exist_ok=True)
    print(json.dumps({'version':version, 'directory':str(output), 'verification':'github','portable':True}))
    return output


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--product', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--engine', type=Path, default=DESTINATION)
    parser.add_argument('--previous', type=Path, help='Preceding published CyInstaller update.json, when one exists')
    parser.add_argument('--websetup', action='store_true', help='Enable only when application releases are publicly accessible')
    args = parser.parse_args()
    build(args.product, args.output, args.engine, args.previous, args.websetup)
