"""Verify the actual release setup, receipts, retained files and optional portable SDK."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
APP = 'mrmybal.cyvr.questdev'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--release', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--system-temp',action='store_true',help='Keep isolated setup fixtures on the system temp volume')
    parser.add_argument('--portable-sdk', action='store_true')
    parser.add_argument('--custom-location', action='store_true',help='Test a separate user-selected location')
    parser.add_argument('--legacy-setup',type=Path,help='Optional existing local Ed25519 prototype; never generate a new signing key')
    parser.add_argument('--legacy-setup-sha256',help='Previously trusted SHA-256 of that prototype setup')
    parser.add_argument('--legacy-fixtures',type=Path,help='Completed GitHub-mode verification releases root')
    parser.add_argument('--fake-adb', type=Path, default=ROOT/'build/cyui-migration/fake_adb.exe')
    args = parser.parse_args()
    release, work = args.release.resolve(), args.output.resolve()
    assert work.is_relative_to(ROOT/'build') and not work.exists()
    update = json.loads((release/'update.json').read_text(encoding='utf-8'))
    manifest = json.loads((release/'cyinstaller.json').read_text(encoding='utf-8'))
    version = (ROOT/'VERSION').read_text(encoding='utf-8').strip()
    assert update['app_id']==APP and update['version']==version
    assert manifest['app']['id']==APP and manifest['signing']=={'mode':'github'}
    assert update['signing']=={'mode':'github'} and not (release/'update.json.sig').exists()
    for line in (release/'SHA256SUMS.txt').read_text(encoding='utf-8').splitlines():
        digest, name = line.split('  ',1)
        file = (release/name).resolve()
        assert file.is_relative_to(release) and hashlib.sha256(file.read_bytes()).hexdigest()==digest
    for item in [*update['assets']['win-x64'].values(),update['manifest']]:
        file = (release/item['file']).resolve()
        assert file.is_relative_to(release) and hashlib.sha256(file.read_bytes()).hexdigest()==item['sha256']
    work.mkdir(parents=True)
    report_dir=work
    if args.system_temp:
        work=Path(tempfile.mkdtemp(prefix='cq-dist-')).resolve()
        (report_dir/'fixture.json').write_text(json.dumps({'directory':str(work)}))
    temporary = work/'tmp'; temporary.mkdir()
    profile = work/'sandbox/LocalAppData'
    data = profile/'CyVR/QuestDev'
    (data/'plugins').mkdir(parents=True)
    (data/'MetricsCaptures').mkdir()
    fixtures = {data/'settings.ini':'theme=navy\nlocale=en\nlog_lines=250000\nlog_memory_mb=256\n',
                data/'plugins/personal.txt':'Keep personal plugin files',
                data/'MetricsCaptures/personal.csv':'time,fps\n0,90\n'}
    for file,content in fixtures.items(): file.write_text(content)
    env = dict(os.environ, CYI_SANDBOX=str(work/'sandbox'), LOCALAPPDATA=str(profile),
               TEMP=str(temporary), TMP=str(temporary), PYTHONDONTWRITEBYTECODE='1')
    for key in ['CYI_RELEASES_DIR','QUESTDEV_CONNECTION','PYTHONPATH','PYTHONHOME','VIRTUAL_ENV']:
        env.pop(key,None)
    target = work/'Custom location é'/'CyVR QuestDev' if args.custom_location else profile/'Programs/CyVR QuestDev'
    assert target.resolve().is_relative_to(work) and not target.exists()
    legacy_verified=False
    if args.legacy_setup:
        assert args.legacy_setup_sha256 and args.legacy_fixtures
        assert hashlib.sha256(args.legacy_setup.read_bytes()).hexdigest()==args.legacy_setup_sha256
        previous=profile/'Programs/CyVR QuestDev Ed25519 prototype'
        assert previous.resolve().is_relative_to(work) and not previous.exists()
        subprocess.run([str(args.legacy_setup.resolve()),'--silent','--dir',str(previous),'--log',str(work/'legacy-setup.jsonl')],env=env,check=True,timeout=900)
        old_receipt=json.loads((profile/'CyInstaller/apps'/APP/'receipt.json').read_text(encoding='utf-8'))
        assert old_receipt.get('publisher_key','').startswith('ed25519:')
        old_cli=previous/'_cyinstall/cyinstall.exe'
        old_env=dict(env,CYI_RELEASES_DIR=str(args.legacy_fixtures.resolve()))
        rejected=subprocess.run([str(old_cli),'--json','update','--app',APP,'--download-only'],env=old_env,capture_output=True,timeout=180)
        (work/'legacy-policy-refusal.log').write_bytes(rejected.stdout+b'\n'+rejected.stderr)
        assert rejected.returncode not in {0,100,102,103},'An Ed25519 installation must not accept a GitHub-mode update'
        assert json.loads((profile/'CyInstaller/apps'/APP/'receipt.json').read_text(encoding='utf-8'))['publisher_key']==old_receipt['publisher_key']
        subprocess.run([str(old_cli),'--json','uninstall','--app',APP,'--yes'],env=env,check=True,timeout=180,stdout=subprocess.DEVNULL)
        for file,content in fixtures.items(): assert file.read_text(encoding='utf-8')==content
        legacy_verified=True
    setup = release/update['assets']['win-x64']['setup']['file']
    setup_args=[str(setup),'--silent','--log',str(work/'setup.jsonl')]
    if args.custom_location: setup_args+=['--dir',str(target)]
    subprocess.run(setup_args,
                   env=env,check=True,timeout=900)
    cli = target/'_cyinstall/cyinstall.exe'
    def command(parts):
        result = subprocess.run([str(cli),'--json',*parts],env=env,capture_output=True,check=True,timeout=180)
        events = []
        for line in result.stdout.decode('utf-8').splitlines():
            try:
                event=json.loads(line)
                if event.get('type')=='result': events.append(event)
            except ValueError: pass
        assert events and events[-1]['code']==0
        return events[-1]
    command(['config','set','auto_check','false'])
    receipt = json.loads((profile/'CyInstaller/apps'/APP/'receipt.json').read_text(encoding='utf-8'))
    assert receipt['version']==version and receipt['signing']=={'mode':'github'}
    assert Path(receipt['install_dir']).resolve()==target
    import winreg
    registration=rf'Software\CyInstaller-Sandbox\HKCU\Software\Microsoft\Windows\CurrentVersion\Uninstall\{APP}'
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER,registration,0,winreg.KEY_READ|winreg.KEY_WOW64_64KEY) as key:
        assert winreg.QueryValueEx(key,'DisplayName')[0]=='CyVR QuestDev'
        assert Path(winreg.QueryValueEx(key,'InstallLocation')[0]).resolve()==target
    assert (work/'sandbox/StartMenu/CyVR QuestDev.lnk').is_file()
    assert not (target/'updater').exists() and (target/'Documentation/Documentation.html').is_file()
    capture = work/'updates.bmp'
    subprocess.run([str(target/'CyVR_QuestDev.exe'),'--adb',str(args.fake_adb.resolve()),'--updates-settings',
                    '--capture',str(capture),'--capture-after-ms','30000'],cwd=ROOT,env=env,
                   creationflags=subprocess.CREATE_NO_WINDOW,check=True,timeout=180)
    stats = Path(str(capture)+'.stats.txt').read_text(encoding='utf-8')
    state = json.loads(next(line[8:] for line in stats.splitlines() if line.startswith('updates=')))
    assert state['managed'] and state['confirmed'] and state['startupChecked'] and not state.get('error'),state
    assert not state.get('portable',False) and state['auto_check'] is False
    assert '250000' in (data/'config/settings.ini').read_text(encoding='utf-8')
    command(['verify'])
    command(['uninstall','--app',APP,'--yes'])
    for file,content in fixtures.items(): assert file.read_text(encoding='utf-8')==content
    assert (data/'config/settings.ini').is_file()
    if args.portable_sdk:
        archive = release/update['assets']['win-x64']['portable']['file']
        subprocess.run(['python',str(ROOT/'tools/verify_release.py'),str(archive),'--output',str(work/'portable'),
                        '--fake-adb',str(args.fake_adb.resolve())],cwd=ROOT,check=True,timeout=600)
    result = {'version':version,'verification':'github','releaseHashesVerified':True,'realOfflineSetup':True,
              'startupConfirmed':True,'engineVerifyPassed':True,'configurationAndPersonalFilesPreserved':True,
              'standardUninstallPreservedData':True,'legacyEd25519TransitionVerified':legacy_verified,
              'portableSdkAnd38McpTools':args.portable_sdk,'customLocation':args.custom_location,'namesVerified':True,'capture':str(capture)}
    (work/'result.json').write_text(json.dumps(result,indent=2))
    (report_dir/'result.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))


if __name__=='__main__': main()
