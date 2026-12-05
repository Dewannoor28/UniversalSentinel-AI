"""Build a portable runtime on the current OS. Public CI builds static preview only.
Optional --ai-project exports a *local*, trusted model pack and requires parity pass.
"""
import argparse, csv, json, os, platform, shutil, subprocess, sys, tarfile, tempfile, itertools, importlib.util
from pathlib import Path
ROOT=Path(__file__).resolve().parent
FORMATS=('Win32','Win64','Dot_Net','APK','ELF','PDF')

def run(args, **kwargs):
    print('>', ' '.join(map(str,args)),flush=True)
    subprocess.run(list(map(str,args)),cwd=ROOT,check=True,**kwargs)

def export_pack(project,dest):
    import numpy as np
    records=[]; dest.mkdir(parents=True,exist_ok=False)
    for ft in FORMATS:
        n='EMBER_'+ft; r=project/'Results_v9'/'ALL'/n; m=project/'Trained_Models_v9'/'ALL'/n/'BEST_validation_F1.joblib'
        q=dest/'Results_v9'/'ALL'/n; z=dest/'Trained_Models_v9'/'ALL'/n; q.mkdir(parents=True);z.mkdir(parents=True)
        for f in ['schema.json','model_comparison.csv']:shutil.copy2(r/f,q/f)
        schema=json.loads((q/'schema.json').read_text(encoding='utf8'))
        if schema.get('schema')!='thrember_v3' or schema.get('file_type')!=ft:raise ValueError('Unexpected schema '+n)
        with (r/'model_comparison.csv').open(encoding='utf-8-sig',newline='') as f: best=next(csv.DictReader(f))['model']
        if not best.replace('_','').isalnum(): raise ValueError('Unexpected model name')
        with np.load(r/'sampled_feature_splits.npz',allow_pickle=False) as a: X=a['X_test'][:32]
        if len(X)==0 or X.shape[1]!=schema['feature_count']: raise ValueError('Missing parity samples '+n)
        np.savez_compressed(q/'sampled_feature_splits.npz',X_test=X)
        pred=best+'_predictions.csv'
        with (r/pred).open(encoding='utf-8-sig',newline='') as f:
            reader=csv.DictReader(f); rows=list(itertools.islice(reader,len(X)))
        if len(rows)!=len(X):raise ValueError('Missing parity predictions '+n)
        with (q/pred).open('w',encoding='utf8',newline='') as f:
            w=csv.DictWriter(f,fieldnames=['malware_probability']);w.writeheader();w.writerows({'malware_probability':row['malware_probability']} for row in rows)
        shutil.copy2(m,z/m.name); records.append({'format':ft,'model':best,'parity_vectors':len(X)})
    (dest/'release_manifest.json').write_text(json.dumps({'scope':'LOCAL TRUSTED AI; redistribution requires review','formats':records},indent=2),encoding='utf8')

def build(args):
    win=sys.platform=='win32'; mac=sys.platform=='darwin'; arch=platform.machine().lower()
    arch={'amd64':'x64','x86_64':'x64','aarch64':'arm64'}.get(arch,arch)
    system='Windows' if win else 'macOS' if mac else 'Linux'; edition='AI-Local' if args.ai_project else 'Static'
    stem=f'UniversalSentinel-{edition}-{system}-{arch}'
    out=ROOT/'release_output';out.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='sentinel-build-',dir=ROOT) as td:
        temp=Path(td);dist=temp/'dist';stage=temp/'UniversalSentinel';stage.mkdir()
        base=[sys.executable,'-m','PyInstaller','--noconfirm','--clean','--onedir','--distpath',dist,'--workpath',temp/'work','--specpath',temp]
        worker_opts=['--console','--name','sentinel-worker','--add-data',str(ROOT/'rules')+':rules','--add-data',str(ROOT/'dashboard.html')+':.','--add-data',str(ROOT/'universal_dashboard.html')+':.']
        if importlib.util.find_spec('androguard') is not None: worker_opts+=['--collect-all','androguard','--copy-metadata','androguard']
        else: print('Optional binary manifest decoder not installed; manifest coverage is limited.')
        if args.ai_project:
            for pkg in ['thrember','sklearn','xgboost','lightgbm','catboost','signify','pefile']:
                worker_opts+=['--collect-all',pkg]
            for pkg in ['numpy','pandas','scikit-learn','xgboost','lightgbm','catboost']:
                worker_opts+=['--copy-metadata',pkg]
            export_pack(Path(args.ai_project).resolve(),stage/'model_pack')
        run(base+worker_opts+[ROOT/'public_worker.py'])
        run(base+['--windowed' if win or mac else '--console','--name','UniversalSentinel','--collect-all','tkinterdnd2','--collect-all','keyring',ROOT/'public_gui.py'])
        if mac:shutil.copytree(dist/'UniversalSentinel.app',stage/'UniversalSentinel.app',symlinks=True)
        else:shutil.copytree(dist/'UniversalSentinel',stage,dirs_exist_ok=True,symlinks=True)
        shutil.copytree(dist/'sentinel-worker',stage/'worker',symlinks=True)
        shutil.copy2(ROOT/'USER_GUIDE.txt',stage/'USER_GUIDE.txt')
        (stage/'EDITION.txt').write_text(edition+'\n'+('Local trusted AI; do not redistribute before rights and security review.' if args.ai_project else 'Static preview: no trained AI models included.'),encoding='utf8')
        worker=stage/'worker'/('sentinel-worker.exe' if win else 'sentinel-worker')
        demo=temp/'demo'; env={**os.environ,'SENTINEL_PROJECT':str(temp/'audit'),'PYTHONIOENCODING':'utf8'};env.pop('SENTINEL_MODEL_ROOT',None)
        run([worker,'--project',temp/'audit','desktop','demo','--out',demo],env=env)
        reports=list(demo.rglob('report.json'))
        if len(reports)!=1 or json.loads(reports[0].read_text(encoding='utf8')).get('mode')!='demo':raise RuntimeError('Frozen demo report missing')
        if not (reports[0].parent/'incomplete_skipped_pending.csv').is_file(): raise RuntimeError('Frozen coverage CSV missing')
        if args.ai_project:
            env['SENTINEL_MODEL_ROOT']=str(stage/'model_pack')
            run([worker,'--project',temp/'audit','--trusted-local-models','check'],env=env)
            audit=json.loads((temp/'audit'/'Deployment_Audit.json').read_text(encoding='utf8'))
            if set(audit)!=set(FORMATS) or not all(x.get('saved_vector_parity')=='pass' for x in audit.values()):raise RuntimeError('Frozen AI parity failed')
        if win:
            zip_path=Path(shutil.make_archive(str(out/stem),'zip',root_dir=temp,base_dir='UniversalSentinel'));print('Portable ZIP:',zip_path)
            if args.installer:
                iscc=shutil.which('ISCC.exe') or next((str(p) for p in [Path(os.environ.get('ProgramFiles(x86)',r'C:\Program Files (x86)'))/'Inno Setup 6'/'ISCC.exe',Path(os.environ.get('ProgramFiles',r'C:\Program Files'))/'Inno Setup 6'/'ISCC.exe'] if p.is_file()),None)
                if not iscc:raise RuntimeError('Inno Setup 6 required for installer; portable ZIP already built.')
                iss=temp/'installer.iss'; appid='UniversalSentinel-'+edition
                iss.write_text(f'''[Setup]\nAppId={appid}\nAppName=UniversalSentinel ({edition})\nAppVersion=10.0.0\nDefaultDirName={{localappdata}}\\Programs\\{appid}\nDefaultGroupName=UniversalSentinel\nPrivilegesRequired=lowest\nOutputDir={out}\nOutputBaseFilename={stem}-Setup\nCompression=lzma2\nSolidCompression=yes\nUninstallDisplayIcon={{app}}\\UniversalSentinel.exe\n[Files]\nSource: "{stage}\\*"; DestDir: "{{app}}"; Flags: ignoreversion recursesubdirs createallsubdirs\n[Icons]\nName: "{{group}}\\UniversalSentinel ({edition})"; Filename: "{{app}}\\UniversalSentinel.exe"\n[Run]\nFilename: "{{app}}\\UniversalSentinel.exe"; Description: "Open UniversalSentinel"; Flags: nowait postinstall skipifsilent\n''',encoding='utf-8-sig')
                run([iscc,iss]); print('Installer:',out/(stem+'-Setup.exe'))
        elif mac:
            run(['ditto','-c','-k','--sequesterRsrc','--keepParent',stage,out/(stem+'.zip')])
        else:
            with tarfile.open(out/(stem+'.tar.gz'),'w:gz') as tf:tf.add(stage,arcname='UniversalSentinel')
    print('Finished:',out,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--ai-project',type=Path,help='Local self-trained models only. Requires original compatible Python libraries.');p.add_argument('--installer',action='store_true',help='Windows only: Inno Setup 6 installer.');a=p.parse_args();build(a)
