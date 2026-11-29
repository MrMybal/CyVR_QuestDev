# Copyright (c) 2026 Cyberalien
# SPDX-License-Identifier: GPL-3.0-only
"""Exercise retained-data relocation and a real update at a custom location."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import winreg

ROOT=Path(__file__).resolve().parents[1]
APP='mrmybal.cyvr.questdev'
REGISTRATION=rf'Software\CyInstaller-Sandbox\HKCU\Software\Microsoft\Windows\CurrentVersion\Uninstall\{APP}'

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--release',type=Path,required=True)
    parser.add_argument('--previous-release',type=Path,required=True)
    parser.add_argument('--verification',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    output=args.output.resolve()
    assert output.is_relative_to(ROOT/'build') and not output.exists()
    output.mkdir(parents=True)
    work=Path(tempfile.mkdtemp(prefix='cq-locations-')).resolve()
    assert work.parent==Path(tempfile.gettempdir()).resolve()
    (output/'fixture.json').write_text(json.dumps({'directory':str(work)}),encoding='utf-8')
    verification=args.verification.resolve()
    assert json.loads((verification/'result.json').read_text(encoding='utf-8'))['githubDiscoveryDownloadApply']
    if (verification/'fixture.json').exists():verification=Path(json.loads((verification/'fixture.json').read_text(encoding='utf-8'))['directory'])
    releases=verification/'releases'
    for directory in [args.release,args.previous_release]:
        for line in (directory/'SHA256SUMS.txt').read_text(encoding='utf-8').splitlines():
            digest,name=line.split('  ',1);file=(directory/name).resolve()
            assert file.is_relative_to(directory.resolve()) and hashlib.sha256(file.read_bytes()).hexdigest()==digest
    operations=[]
    for case in ['relocation','custom-update']:
        sandbox=work/case/'sandbox';profile=sandbox/'LocalAppData'
        data=profile/'CyVR/QuestDev';(data/'plugins').mkdir(parents=True)
        retained={data/'settings.ini':'theme=navy\nlocale=en\nlog_lines=250000\nlog_memory_mb=256\n',data/'plugins/personal.txt':'Personal plugin retained'}
        for file,value in retained.items():file.write_text(value,encoding='utf-8')
        env=dict(os.environ,CYI_SANDBOX=str(sandbox),LOCALAPPDATA=str(profile),CYI_RELEASES_DIR=str(releases),PYTHONDONTWRITEBYTECODE='1')
        for key in ['QUESTDEV_CONNECTION','PYTHONPATH','PYTHONHOME','VIRTUAL_ENV']:env.pop(key,None)
        def run(exe,parts,expected=0):
            result=subprocess.run([str(exe),*map(str,parts)],env=env,cwd=ROOT,capture_output=True,timeout=900)
            assert result.returncode==expected,(case,parts,result.returncode,(result.stdout+result.stderr).decode('utf-8',errors='replace'))
            return result
        def setup(directory,target=None,expected=0):
            executable=next(directory.glob('*-setup.exe'))
            parts=['--silent','--log',work/case/'setup.log']
            if target is not None:parts+=['--dir',target]
            return run(executable,parts,expected)
        def receipt():return json.loads((profile/'CyInstaller/apps'/APP/'receipt.json').read_text(encoding='utf-8'))
        def cli(target,parts):return run(target/'_cyinstall/cyinstall.exe',['--json',*parts])
        def names(target):
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,REGISTRATION,0,winreg.KEY_READ|winreg.KEY_WOW64_64KEY) as key:
                assert winreg.QueryValueEx(key,'DisplayName')[0]=='CyVR QuestDev'
                assert Path(winreg.QueryValueEx(key,'InstallLocation')[0]).resolve()==target.resolve()
            assert (sandbox/'StartMenu/CyVR QuestDev.lnk').is_file()
        def probe(target,name,updated_from=None):
            cli(target,['config','set','auto_check','false'])
            image=work/case/(name+'.bmp')
            parts=['--adb',ROOT/'build/cyui-migration/fake_adb.exe','--updates-settings','--frames','20','--capture',image,'--capture-after-ms','30000']
            if updated_from:parts+=['--cy-updated-from',updated_from]
            run(target/'CyVR_QuestDev.exe',parts)
            stats=Path(str(image)+'.stats.txt').read_text(encoding='utf-8')
            state=json.loads(next(line[8:] for line in stats.splitlines() if line.startswith('updates=')))
            assert state['managed'] and state['confirmed'] and not state.get('error'),state
            if updated_from:assert 'updated_from='+updated_from in stats
        if case=='relocation':
            old=profile/'Programs/CyVR QuestDev-CyInstaller'
            setup(args.previous_release)
            record=receipt();assert Path(record['install_dir']).resolve()==old and record['signing']=={'mode':'github'}
            cli(old,['config','set','channel','stable']);cli(old,['config','set','auto_check','false'])
            settings=profile/'CyInstaller/apps'/APP/'settings.json'
            engine_settings=json.loads(settings.read_text(encoding='utf-8'))
            # Only the installed engine removes its registered program; no rename or receipt edits.
            cli(old,['uninstall','--app',APP,'--yes'])
            assert json.loads(settings.read_text(encoding='utf-8'))==engine_settings
            for file,value in retained.items():assert file.read_text(encoding='utf-8')==value
            target=profile/'Programs/CyVR QuestDev';target.mkdir(parents=True)
            sentinel=target/'personal.txt';sentinel.write_text('Occupied normal target',encoding='utf-8')
            setup(args.release,expected=2)
            assert sentinel.read_text(encoding='utf-8')=='Occupied normal target'
            assert not (target/'CyVR_QuestDev.exe').exists()
            sentinel.unlink();target.rmdir() # Only our exact sentinel and now-empty fixture directory.
            setup(args.release)
            assert json.loads(settings.read_text(encoding='utf-8'))==engine_settings
            assert receipt()['signing']==record['signing'] and receipt()['app_id']==APP
            assert Path(receipt()['install_dir']).resolve()==target
            names(target);probe(target,'relocated-start');cli(target,['verify'])
        else:
            target=work/case/'Chosen placement é'/'CyVR QuestDev'
            setup(releases/'MrMybal/CyVR_QuestDev/v1.0.0',target)
            assert Path(receipt()['install_dir']).resolve()==target
            names(target);probe(target,'custom-start')
            cli(target,['update','--apply'])
            assert receipt()['version']=='1.1.0' and Path(receipt()['install_dir']).resolve()==target
            names(target);probe(target,'custom-updated','1.0.0');cli(target,['verify'])
        for file,value in retained.items():assert file.read_text(encoding='utf-8')==value
        assert '250000' in (data/'config/settings.ini').read_text(encoding='utf-8')
        cli(target,['uninstall','--app',APP,'--yes'])
        for file,value in retained.items():assert file.read_text(encoding='utf-8')==value
        assert not (target/'CyVR_QuestDev.exe').exists() and not (sandbox/'StartMenu/CyVR QuestDev.lnk').exists()
        try:winreg.OpenKey(winreg.HKEY_CURRENT_USER,REGISTRATION).Close()
        except FileNotFoundError:pass
        else:raise AssertionError('Uninstall registration was retained')
        operations.append(case);print(case+': OK',flush=True)
    result={'controlledRelocationPreservedData':True,'occupiedDefaultRefused':True,'customLocationUpdateAndUninstall':True,'realNamesVerified':True,'cases':operations}
    (output/'result.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
