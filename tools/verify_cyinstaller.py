"""Exercise real GitHub-mode QuestDev installs/updates in CyInstaller's isolated sandbox."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import time
import tempfile
import zipfile
from setup_cyinstaller import DESTINATION

ROOT = Path(__file__).resolve().parents[1]
APP_ID = 'mrmybal.cyvr.questdev'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--product', type=Path, required=True)
    parser.add_argument('--first-exe', type=Path, required=True, help='QuestDev compiled as 1.0.0')
    parser.add_argument('--next-exe', type=Path, required=True, help='QuestDev compiled as 1.1.0')
    parser.add_argument('--engine', type=Path, default=DESTINATION)
    parser.add_argument('--fake-adb', type=Path, default=ROOT/'build/cyui-migration/fake_adb.exe')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--system-temp',action='store_true',help='Keep isolated install fixtures on the system temp volume; write their location under --output')
    parser.add_argument('--pause-for-ui', action='store_true', help='Pause for a native Later/normal-close verification')
    parser.add_argument('--reuse-releases',type=Path,help='Previously generated verification releases; all assets and native executable hashes are rechecked')
    args = parser.parse_args()
    work = args.output.resolve()
    if not work.is_relative_to(ROOT/'build') or work.exists():
        raise RuntimeError('Use a new verification directory under this application build/')
    work.mkdir(parents=True)
    report_dir=work
    if args.system_temp:
        work=Path(tempfile.mkdtemp(prefix='cq-install-')).resolve()
        (report_dir/'fixture.json').write_text(json.dumps({'directory':str(work)}))
    sandbox = work/'sandbox'
    packaging = Path(tempfile.mkdtemp(prefix='cq-qa-')).resolve()
    temporary = packaging/'tmp';temporary.mkdir()
    profile = sandbox/'LocalAppData'
    releases = work/'releases'
    env = dict(os.environ, CYI_SANDBOX=str(sandbox), CYI_RELEASES_DIR=str(releases),
               LOCALAPPDATA=str(profile), TEMP=str(temporary), TMP=str(temporary), PYTHONDONTWRITEBYTECODE='1')
    for name in ['QUESTDEV_CONNECTION','PYTHONPATH','PYTHONHOME','VIRTUAL_ENV']:
        env.pop(name, None)
    cli = args.engine.resolve()/'cyinstall.exe'
    operations = []

    def invoke(label, arguments, executable=cli, expected=(0,), timeout=900, machine=True):
        completed = subprocess.run([str(executable),*(['--json'] if machine else []),*map(str,arguments)], env=env,
                                   capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=timeout)
        (work/(label+'.log')).write_text(completed.stdout+'\n'+completed.stderr, encoding='utf-8')
        events = []
        for line in completed.stdout.splitlines():
            try:
                item=json.loads(line)
                if item.get('type')=='result':events.append(item)
            except (ValueError, AttributeError):pass
        assert completed.returncode in expected, f'{label} failed ({completed.returncode}); see its private log'
        if machine:assert events and events[-1]['code']==completed.returncode, label+' missing final result'
        operations.append({'operation':label, 'code':completed.returncode})
        print(label+': OK',flush=True)
        return events[-1] if events else {'code':completed.returncode}

    manifest = json.loads((ROOT/'.cyinstaller/cyinstaller.json').read_text(encoding='utf-8'))
    assert manifest['signing']=={'mode':'github'},'Acceptance must not generate or use signing keys'
    definition = work/'definition';shutil.copytree(ROOT/'.cyinstaller/assets',definition/'assets')
    manifest_file=definition/'cyinstaller.json';manifest_file.write_text(json.dumps(manifest,ensure_ascii=False),encoding='utf-8')
    changelog=work/'CHANGELOG.md';changelog.write_text('# Test releases\n\n## [1.1.0] - 2026-11-27\n- Next verification version.\n\n## [1.0.0] - 2026-11-27\n- First verification version.\n')

    def release(version, binary, previous=None):
        out=releases/'MrMybal/CyVR_QuestDev'/('v'+version)
        cached=args.reuse_releases.resolve()/('v'+version) if args.reuse_releases else None
        if cached and (cached/'update.json').is_file():
            metadata=json.loads((cached/'update.json').read_text(encoding='utf-8'))
            assert metadata['app_id']==APP_ID and metadata['version']==version and metadata['signing']=={'mode':'github'}
            for asset in [*metadata['assets']['win-x64'].values(),metadata['manifest']]:
                file=(cached/asset['file']).resolve();assert file.is_relative_to(cached)
                assert hashlib.sha256(file.read_bytes()).hexdigest()==asset['sha256']
            with zipfile.ZipFile(cached/metadata['assets']['win-x64']['payload']['file']) as archive:
                assert hashlib.sha256(archive.read('CyVR_QuestDev.exe')).hexdigest()==hashlib.sha256(binary.read_bytes()).hexdigest()
                assert archive.read('VERSION').decode().strip()==version
            shutil.copytree(cached,out)
            operations.append({'operation':'reuse-verified-release-'+version,'code':0})
            print('Reused verified release '+version,flush=True)
            return out
        payload=packaging/('payload-'+version);shutil.copytree(args.product,payload)
        shutil.copyfile(binary,payload/'CyVR_QuestDev.exe')
        (payload/'VERSION').write_text(version+'\n')
        metadata=json.loads((payload/'RELEASE.json').read_text(encoding='utf-8'));metadata['version']=version
        (payload/'RELEASE.json').write_text(json.dumps(metadata))
        metadata=json.loads((payload/'UI-BUILD.json').read_text(encoding='utf-8'));metadata.update(version=version,sha256=hashlib.sha256(binary.read_bytes()).hexdigest())
        (payload/'UI-BUILD.json').write_text(json.dumps(metadata))
        generated=packaging/('release-'+version)
        command=['release','--manifest',manifest_file,'--changelog',changelog,'--app-dir',payload,
                 '--version',version,'--out',generated,'--no-websetup']
        if previous:command+=['--previous',previous/'update.json']
        invoke('release-'+version,command)
        shutil.copytree(generated,out)
        return out

    old=profile/'Programs/CyVR QuestDev';old.mkdir(parents=True)
    old_marker=old/'legacy-program.txt';old_marker.write_text('old program: preserve until migration confirmed')
    data=profile/'CyVR/QuestDev';(data/'plugins').mkdir(parents=True);(data/'MetricsCaptures').mkdir()
    (data/'settings.ini').write_text('theme=amber-night\nlocale=fr\nlog_lines=250000\nlog_memory_mb=256\n')
    (data/'plugins/personal.cyplugin').write_text('personal fixture')
    (data/'MetricsCaptures/personal.csv').write_text('time,fps\n0,90\n')
    (data/'updates').mkdir();(data/'updates/preferences.json').write_text('{"channel":"alpha","autoCheck":false,"useGit":true}')
    sentinels={p:p.read_bytes() for p in [old_marker,data/'settings.ini',data/'plugins/personal.cyplugin',data/'MetricsCaptures/personal.csv']}
    first=release('1.0.0',args.first_exe.resolve())
    setup=first/'CyVR_QuestDev-1.0.0-win-x64-setup.exe'
    invoke('occupied-destination',['--silent','--dir',old,'--log',work/'occupied-events.jsonl'],executable=setup,expected=(2,1,7),machine=False)
    assert old_marker.read_bytes()==sentinels[old_marker]
    target=profile/'Programs/CyVR QuestDev-CyInstaller'
    assert target.is_relative_to(work) and not target.exists()
    invoke('offline-setup',['--silent','--dir',target,'--log',work/'setup-events.jsonl'],executable=setup,machine=False)
    installed=target/'_cyinstall/cyinstall.exe'
    assert (target/'_cyinstall/app-install.json').is_file() and (target/'_cyinstall/cyinstall-ui.exe').is_file()

    def receipt():
        value=json.loads((profile/'CyInstaller/apps'/APP_ID/'receipt.json').read_text(encoding='utf-8'))
        assert Path(value['install_dir']).resolve()==target.resolve() and target.is_relative_to(work)
        return value

    def probe(name, updated_from=None):
        capture=work/(name+'.bmp')
        command=[str(target/'CyVR_QuestDev.exe'),'--adb',str(args.fake_adb.resolve()),'--updates-settings',
                 '--capture',str(capture),'--frames','20','--capture-after-ms','60000']
        if updated_from:command+=['--cy-updated-from',updated_from]
        app=subprocess.Popen(command,env=env,cwd=target,creationflags=subprocess.CREATE_NO_WINDOW)
        assert app.wait(timeout=180)==0, name+' exited abnormally'
        stats=Path(str(capture)+'.stats.txt').read_text(encoding='utf-8')
        state=json.loads(next(line[8:] for line in stats.splitlines() if line.startswith('updates=')))
        assert state.get('managed') and state.get('confirmed'), name+' did not confirm healthy startup'
        assert not state.get('rollbackSuggested')
        if updated_from:assert 'updated_from='+updated_from in stats
        assert (data/'config/settings.ini').is_file() and '250000' in (data/'config/settings.ini').read_text(encoding='utf-8')
        return command

    assert receipt()['version']=='1.0.0'
    probe('first-start')
    invoke('manual-check-first',['check','--app',APP_ID],executable=installed)
    second=release('1.1.0',args.next_exe.resolve(),first)
    result=invoke('update-check',['check','--app',APP_ID],executable=installed,expected=(100,))
    assert result['current_version']=='1.0.0' and result['latest_version']=='1.1.0'
    if args.pause_for_ui:
        ui_app=subprocess.Popen([str(target/'CyVR_QuestDev.exe'),'--adb',str(args.fake_adb.resolve()),'--updates-settings',
                                 '--capture',str(work/'ui-app.bmp'),'--capture-after-ms','90000'],env=env,cwd=target,creationflags=subprocess.CREATE_NO_WINDOW)
        subprocess.Popen([str(target/'_cyinstall/cyinstall-ui.exe'),'update','ui','--wait-pid',str(ui_app.pid),'--relaunch'],env=env,cwd=target/'_cyinstall',creationflags=subprocess.CREATE_NO_WINDOW)
        (work/'ui-ready.json').write_text(json.dumps({'pid':ui_app.pid,'application':str(target/'CyVR_QuestDev.exe')}))
        deadline=time.monotonic()+600
        while not (work/'ui-complete.json').exists():
            assert time.monotonic()<deadline,'UI verification marker missing';time.sleep(.25)
        check=json.loads((work/'ui-complete.json').read_text(encoding='utf-8'))
        assert ui_app.poll() is None,'Later did not leave the application running'
        assert ui_app.wait(timeout=180)==0,'the native UI test did not finish normally'
        operations.append({'operation':'native-update-window-later','code':0,'verification':check})
    assert not (second/'update.json.sig').exists(),'GitHub mode must not announce a cryptographic signature'
    payload=second/'CyVR_QuestDev-1.1.0-win-x64.zip';signed_payload=payload.read_bytes();payload.write_bytes(signed_payload[:-1]+bytes([signed_payload[-1]^1]))
    invoke('reject-payload',['update','--app',APP_ID,'--download-only'],executable=installed,expected=(4,))
    payload.write_bytes(signed_payload)
    # The engine downloads payload before manifest. Reject payload first so a
    # previously verified cached payload cannot make that corruption test moot.
    manifest_file=second/'cyinstaller.json';original_manifest=manifest_file.read_bytes()
    manifest_file.write_bytes(original_manifest+b' ')
    invoke('reject-manifest',['update','--app',APP_ID,'--download-only'],executable=installed,expected=(4,))
    manifest_file.write_bytes(original_manifest)
    invoke('download',['update','--app',APP_ID,'--download-only'],executable=installed,expected=(102,))
    next_capture=work/'relaunch.bmp'
    relaunch=['--adb',str(args.fake_adb.resolve()),'--updates-settings','--capture',str(next_capture),'--frames','20','--capture-after-ms','60000']
    capture=work/'before-update.bmp'
    caller=subprocess.Popen([str(target/'CyVR_QuestDev.exe'),'--adb',str(args.fake_adb.resolve()),
                             '--capture',str(capture),'--capture-after-ms','10000'],env=env,cwd=target,creationflags=subprocess.CREATE_NO_WINDOW)
    updater=subprocess.Popen([str(installed),'--json','update','--app',APP_ID,'--apply','--wait-pid',str(caller.pid),
                              '--relaunch','--relaunch-args',subprocess.list2cmdline(relaunch)],env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    time.sleep(1);assert updater.poll() is None,'engine did not wait for the calling application'
    assert caller.wait(timeout=90)==0
    stdout,stderr=updater.communicate(timeout=1200)
    (work/'apply.log').write_bytes(stdout+b'\n'+stderr)
    assert updater.returncode==0,'engine apply failed; inspect apply.log'
    deadline=time.monotonic()+180
    while not Path(str(next_capture)+'.stats.txt').exists():
        assert time.monotonic()<deadline,'relaunch capture missing';time.sleep(.2)
    stats=Path(str(next_capture)+'.stats.txt').read_text(encoding='utf-8')
    assert 'updated_from=1.0.0' in stats and '"confirmed":true' in stats
    assert receipt()['version']=='1.1.0' and receipt()['previous_version']=='1.0.0'
    time.sleep(2) # The capture process finishes teardown before further maintenance.
    for path,content in sentinels.items():assert path.read_bytes()==content
    invoke('rollback',['rollback','--app',APP_ID,'--yes'],executable=installed)
    assert receipt()['version']=='1.0.0'
    invoke('apply-for-startup-test',['update','--app',APP_ID,'--apply'],executable=installed)
    codes=[]
    for index in range(4):codes.append(invoke('startup-'+str(index),['startup','--app',APP_ID],executable=installed,expected=(0,103))['code'])
    assert 103 in codes,'unconfirmed startup never suggested recovery'
    invoke('confirm',['confirm','--app',APP_ID],executable=installed)
    invoke('confirmed-startup',['startup','--app',APP_ID],executable=installed)
    # Standard uninstall preserves both current configuration and all personal content.
    receipt()
    invoke('uninstall',['uninstall','--app',APP_ID,'--yes'],executable=installed)
    for path,content in sentinels.items():assert path.read_bytes()==content
    assert (data/'config/settings.ini').is_file()
    report={'operations':operations,'actualQuestDevVersions':['1.0.0','1.1.0'],'personalFilesPreserved':True,
            'githubDiscoveryDownloadApply':True,'nativeStartupConfirmed':True,'relaunchArgumentVerified':True,'rollback':True}
    (work/'result.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    (report_dir/'result.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
