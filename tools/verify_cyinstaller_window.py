"""Run CyInstaller's documented capture/autopilot test API on an isolated QuestDev install."""
from pathlib import Path
import argparse
import json
import os
import subprocess
import time
import tempfile

ROOT=Path(__file__).resolve().parents[1]
APP='mrmybal.cyvr.questdev'


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verification',type=Path,required=True)
    parser.add_argument('--case',default='window')
    args=parser.parse_args()
    work=args.verification.resolve()
    assert work.is_relative_to(ROOT/'build') and (work/'result.json').is_file()
    assert json.loads((work/'result.json').read_text(encoding='utf-8'))['rollback']
    if (work/'fixture.json').is_file():
        fixture=Path(json.loads((work/'fixture.json').read_text(encoding='utf-8'))['directory']).resolve()
        assert fixture.parent==Path(tempfile.gettempdir()).resolve() and fixture.name.startswith('cq-install-')
        work=fixture
    profile=work/'sandbox/LocalAppData'
    (work/'tmp').mkdir(exist_ok=True)
    env=dict(os.environ,CYI_SANDBOX=str(work/'sandbox'),CYI_RELEASES_DIR=str(work/'releases'),
             LOCALAPPDATA=str(profile),TEMP=str(work/'tmp'),TMP=str(work/'tmp'),PYTHONDONTWRITEBYTECODE='1')
    assert args.case.isalnum(), 'Use a simple case identifier'
    target=profile/('Programs/CyVR QuestDev-CyInstaller-'+args.case)
    assert target.is_relative_to(work) and not target.exists()
    setup=work/'releases/MrMybal/CyVR_QuestDev/v1.0.0/CyVR_QuestDev-1.0.0-win-x64-setup.exe'
    subprocess.run([str(setup),'--silent','--dir',str(target),'--log',str(work/'window-setup.jsonl')],env=env,check=True,timeout=180)
    cli=target/'_cyinstall/cyinstall.exe'
    def receipt():
        value=json.loads((profile/'CyInstaller/apps'/APP/'receipt.json').read_text(encoding='utf-8'))
        assert Path(value['install_dir']).resolve()==target.resolve()
        return value
    assert receipt()['version']=='1.0.0'
    capture=work/(args.case+'-caller.bmp')
    app=subprocess.Popen([str(target/'CyVR_QuestDev.exe'),'--adb',str(ROOT/'build/cyui-migration/fake_adb.exe'),
                          '--updates-settings','--capture',str(capture),'--capture-after-ms','60000'],env=env,cwd=target,
                         creationflags=subprocess.CREATE_NO_WINDOW)
    # This is the engine's built-in test interface, not desktop input automation.
    # It accepts the update and captures its actual pages; it does not test Later.
    shots=work/(args.case+'-captures');shots.mkdir()
    subprocess.run([str(target/'_cyinstall/cyinstall-ui.exe'),'update','ui','--wait-pid',str(app.pid),
                    '--lang','en','--capture-dir',str(shots)],env=env,check=True,timeout=180)
    deadline=time.monotonic()+120
    while receipt()['version']!='1.1.0' or not any(shots.glob('*Done.png')):
        assert time.monotonic()<deadline,'update window did not finish';time.sleep(.2)
    assert app.wait(timeout=30)==0,'normal engine close request failed'
    assert not capture.exists(),'the app exited on its capture timer instead of the engine close request'
    time.sleep(2)
    result={'engineWindowAutopilot':True,'nativeCallerClosedNormally':True,'version':'1.1.0',
            'capturedPages':[p.name for p in sorted(shots.glob('*.png'))],'manualLaterClickVerified':False}
    subprocess.run([str(cli),'--json','uninstall','--app',APP,'--yes'],env=env,check=True,timeout=180,stdout=subprocess.DEVNULL)
    assert (profile/'CyVR/QuestDev/config/settings.ini').is_file()
    (work/(args.case+'-result.json')).write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
