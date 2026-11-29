"""Verify real QuestDev portable updates beside another copy and an installed app."""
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

ROOT = Path(__file__).resolve().parents[1]
APP = 'mrmybal.cyvr.questdev'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verification', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--system-temp',action='store_true',help='Keep isolated portable fixtures on the system temp volume')
    parser.add_argument('--fake-adb', type=Path, default=ROOT/'build/cyui-migration/fake_adb.exe')
    args = parser.parse_args()
    source, work = args.verification.resolve(), args.output.resolve()
    assert source.is_relative_to(ROOT/'build') and (source/'result.json').is_file()
    assert json.loads((source/'result.json').read_text(encoding='utf-8'))['githubDiscoveryDownloadApply']
    if (source/'fixture.json').is_file(): source=Path(json.loads((source/'fixture.json').read_text(encoding='utf-8'))['directory']).resolve()
    assert work.is_relative_to(ROOT/'build') and not work.exists()
    work.mkdir(parents=True)
    report_dir=work
    if args.system_temp:
        work=Path(tempfile.mkdtemp(prefix='cq-portable-')).resolve()
        (report_dir/'fixture.json').write_text(json.dumps({'directory':str(work)}))
    temporary = work/'tmp'; temporary.mkdir()
    profile = work/'sandbox/LocalAppData'
    releases = source/'releases/MrMybal/CyVR_QuestDev'
    env = dict(os.environ, CYI_SANDBOX=str(work/'sandbox'), CYI_RELEASES_DIR=str(source/'releases'),
               LOCALAPPDATA=str(profile), TEMP=str(temporary), TMP=str(temporary), PYTHONDONTWRITEBYTECODE='1')
    for name in ['QUESTDEV_CONNECTION','PYTHONPATH','PYTHONHOME','VIRTUAL_ENV']:
        env.pop(name, None)
    operations = []

    def run(program, arguments, expected=0, timeout=180):
        result = subprocess.run([str(program), *map(str, arguments)], env=env, capture_output=True, timeout=timeout)
        assert result.returncode == expected, (program.name, arguments, result.returncode, (result.stdout+result.stderr).decode(errors='replace'))
        return result.stdout

    def cli(folder, arguments, expected=0):
        output = run(folder/'_cyinstall/cyinstall.exe', ['--json',*arguments], expected)
        results = []
        for line in output.decode('utf-8').splitlines():
            try:
                event = json.loads(line)
                if event.get('type') == 'result': results.append(event)
            except ValueError: pass
        assert results and results[-1]['code'] == expected
        operations.append({'operation':arguments[0], 'copy':folder.name, 'code':expected})
        return results[-1]

    def extract(archive, target):
        target.mkdir()
        with zipfile.ZipFile(archive) as content:
            for item in content.infolist(): assert (target/item.filename).resolve().is_relative_to(target)
            content.extractall(target)

    def move(folder, target):
        assert folder.resolve().is_relative_to(work) and target.resolve().is_relative_to(work) and not target.exists()
        shutil.move(folder, target)
        return target

    old = releases/'v1.0.0'
    installed = profile/'Programs/CyVR QuestDev installed fixture'
    assert installed.resolve().is_relative_to(work) and not installed.exists()
    run(old/'CyVR_QuestDev-1.0.0-win-x64-setup.exe', ['--silent','--dir',installed,'--log',work/'setup.jsonl'])
    copy_a, copy_b = work/'portable A', work/'portable B'
    for folder in [copy_a, copy_b]:
        extract(old/'CyVR_QuestDev-1.0.0-win-x64-portable.zip', folder)
        assert (folder/'CyInstallerUpdate.exe').is_file()
        data = folder/'UserData'
        (data/'config').mkdir(parents=True)
        (data/'plugins').mkdir()
        (data/'MetricsCaptures').mkdir()
        (data/'config/settings.ini').write_text('theme=navy\nlocale=en\nlog_lines=250000\nlog_memory_mb=256\n')
        (data/'plugins/personal.txt').write_text(folder.name)
        (data/'MetricsCaptures/personal.csv').write_text('time,fps\n0,90\n')
    copy_a = move(copy_a, work/'Portable déplacée')
    for folder in [installed,copy_a,copy_b]: cli(folder, ['config','set','auto_check','false'])

    def start(folder, name, capture_delay=180000):
        image = work/(name+'.bmp')
        process = subprocess.Popen([str(folder/'CyVR_QuestDev.exe'),'--adb',str(args.fake_adb.resolve()),
                                    '--updates-settings','--frames','20','--capture',str(image),'--capture-after-ms',str(capture_delay)],
                                   cwd=ROOT, env=env, creationflags=subprocess.CREATE_NO_WINDOW)
        return process, image

    app_installed, image_installed = start(installed,'installed')
    app_b, image_b = start(copy_b,'copy-b')
    app_a, image_a = start(copy_a,'caller-a',600000)
    applications = [app_installed,app_b,app_a]
    for folder, connection in [(installed,profile/'CyVR/QuestDev/assistant/connection.json'),
                               (copy_a,copy_a/'UserData/assistant/connection.json'),
                               (copy_b,copy_b/'UserData/assistant/connection.json')]:
        deadline = time.monotonic()+120
        while not connection.is_file():
            assert all(p.poll() is None for p in applications), 'Independent instances could not coexist'
            assert time.monotonic()<deadline, 'Core did not start in its own data folder'
            time.sleep(.1)
        code = "import json,sys;from sdk import QuestDevClient\nwith QuestDevClient(sys.argv[1]) as c: print(json.dumps(c.invoke('get_context')['context']['updates']))"
        deadline = time.monotonic()+120
        while True:
            state = json.loads(run(folder/'runtime/python/Scripts/python.exe',['-B','-c',code,connection],timeout=30))
            if state.get('confirmed'): break
            assert time.monotonic()<deadline, 'Native startup was not confirmed'
            time.sleep(.1)
        assert state['managed'] and state.get('portable',False)==(folder!=installed)
    assert all(p.poll() is None for p in applications)
    receipt_installed = profile/'CyInstaller/apps'/APP/'receipt.json'
    snapshot = {p:p.read_bytes() for p in [receipt_installed,copy_b/'_cyinstall/state/receipt.json',
                                         copy_a/'UserData/plugins/personal.txt',copy_a/'UserData/MetricsCaptures/personal.csv']}
    remote = releases/'v1.1.0/CyVR_QuestDev-1.1.0-win-x64-portable-payload.zip'
    original = remote.read_bytes(); remote.write_bytes(original+b'corruption')
    try: cli(copy_a,['update','--download-only'],4)
    finally: remote.write_bytes(original)
    cli(copy_a,['check'],100)
    shots = work/'update-window'; shots.mkdir()
    capture = work/'relaunch.bmp'
    relaunch = subprocess.list2cmdline(['--adb',str(args.fake_adb.resolve()),'--updates-settings',
                                      '--frames','20','--capture',str(capture),'--capture-after-ms','60000'])
    run(copy_a/'_cyinstall/cyinstall-ui.exe',['update','ui','--wait-pid',app_a.pid,'--relaunch',
          '--relaunch-args',relaunch,'--lang','en','--capture-dir',shots],timeout=600)
    deadline = time.monotonic()+600
    while not any(shots.glob('*Done.png')) or not Path(str(capture)+'.stats.txt').is_file():
        assert time.monotonic()<deadline, 'Portable native update/relaunch did not finish'
        time.sleep(.2)
    assert app_a.wait(timeout=20)==0 and not image_a.exists(), 'Caller did not close through the engine normally'
    stats = Path(str(capture)+'.stats.txt').read_text(encoding='utf-8')
    assert 'updated_from=1.0.0' in stats and '"confirmed":true' in stats
    assert json.loads((copy_a/'_cyinstall/state/receipt.json').read_text(encoding='utf-8'))['version']=='1.1.0'
    for path,value in snapshot.items(): assert path.read_bytes()==value, str(path)+' changed unexpectedly'
    time.sleep(3)  # The capture app completes normal runtime teardown before the folder moves again.
    copy_a = move(copy_a, work/'Portable moved again')
    cli(copy_a,['rollback'])
    cli(copy_a,['verify'])
    assert json.loads((copy_a/'_cyinstall/state/receipt.json').read_text(encoding='utf-8'))['version']=='1.0.0'
    assert (copy_a/'UserData/plugins/personal.txt').read_text(encoding='utf-8')=='portable A'
    assert '250000' in (copy_a/'UserData/config/settings.ini').read_text(encoding='utf-8')
    for app,image in [(app_installed,image_installed),(app_b,image_b)]:
        assert app.wait(timeout=240)==0 and image.is_file(), 'Another copy was closed by this update'
    for path in [receipt_installed,copy_b/'_cyinstall/state/receipt.json']: assert path.read_bytes()==snapshot[path]
    cli(installed,['uninstall','--app',APP,'--yes'])
    result = {'verification':'github','coexistingNativeInstances':3,'movedPortableUpdated':True,
              'nativeCallerClosedNormally':True,'relaunchArgumentAndStartupConfirmed':True,
              'tamperedPortablePayloadRejected':True,'otherCopiesUnchanged':True,
              'rollbackAfterSecondMove':True,'userDataPreserved':True,'manualLaterClickVerified':False,
              'operations':operations}
    (work/'result.json').write_text(json.dumps(result,indent=2))
    (report_dir/'result.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))


if __name__ == '__main__': main()
