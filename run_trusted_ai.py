"""Run desktop AI with a separately supplied trusted model project and compatible Python."""
import argparse,os,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('project',type=Path);a=p.parse_args(); project=a.project.resolve()
    if not (project/'Trained_Models_v9'/'ALL').is_dir() or not (project/'Results_v9'/'ALL').is_dir():p.error('Model project/pack missing trained models or parity data.')
    if input('Only use your own or independently verified trusted joblib files. Type YES: ').strip()!='YES':raise SystemExit('Cancelled')
    env=os.environ.copy();env.pop('SENTINEL_PUBLIC',None);env.pop('SENTINEL_SOURCE_PREVIEW',None);env.pop('SENTINEL_MODEL_ROOT',None);env['SENTINEL_PROJECT']=str(project)
    subprocess.run([sys.executable,str(ROOT/'scan_ai.py'),'--project',str(project),'--trusted-local-models','check'],cwd=ROOT,env=env,check=True)
    env['SENTINEL_TRUST_CONFIRMED']='1';subprocess.run([sys.executable,str(ROOT/'desktop.py')],cwd=ROOT,env=env,check=True)
