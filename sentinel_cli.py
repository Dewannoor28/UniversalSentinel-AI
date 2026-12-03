"""Unified source CLI for authorized local inspection."""
import argparse, getpass, os, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def main():
    p=argparse.ArgumentParser(prog='sentinel_cli',description=__doc__)
    sub=p.add_subparsers(dest='command',required=True)
    scan=sub.add_parser('scan')
    scan.add_argument('mode',choices=['file','folder','archive','apk','quick','demo','inventory','deep','full','browser','startup'])
    scan.add_argument('path',nargs='?')
    scan.add_argument('--out',type=Path,default=Path.home()/'UniversalSentinel_Reports')
    scan.add_argument('--clamav',action='store_true')
    scan.add_argument('--apk-manifest',action='store_true')
    scan.add_argument('--trusted-project',type=Path,help='Explicitly trust your own compatible local joblib model project')
    scan.add_argument('--xai',action='store_true')
    scan.add_argument('--max-files',type=int)
    rep=sub.add_parser('reputation',help='Opt-in supplementary reputation for review rows in saved reports')
    rep.add_argument('reports',nargs='+',type=Path);rep.add_argument('--limit',type=int,default=4)
    rep.add_argument('--cache',type=Path,default=Path.home()/'.universalsentinel-reputation'/'cache.sqlite3')
    rep.add_argument('--consent',action='store_true',help='Confirm permitted API use and sending SHA-256 hashes')
    sub.add_parser('doctor')
    a=p.parse_args()
    if a.command=='doctor':
        import shutil, importlib.util
        print('Python:',sys.version.split()[0])
        for name in ('clamscan','adb','docker'):print(name+':',shutil.which(name) or 'not found (optional)')
        print('Androguard:',bool(importlib.util.find_spec('androguard')))
        print('VT_API_KEY configured:',bool(os.getenv('VT_API_KEY')))
        return 0
    if a.command=='reputation':
        if not a.consent:p.error('Use --consent only after reviewing VirusTotal terms and agreeing to send hashes.')
        if not 0<=a.limit<=500:p.error('limit must be 0..500')
        from reputation import enrich
        key=os.getenv('VT_API_KEY') or getpass.getpass('VirusTotal API key (not stored): ')
        a.cache.parent.mkdir(parents=True,exist_ok=True)
        enrich(a.reports,a.cache,key,a.limit);return 0
    mode='folder' if a.mode in ('file','folder','archive','apk') else a.mode
    if (mode=='folder')!=bool(a.path):p.error('Specify a path for file/folder/archive/apk only.')
    env=os.environ.copy();env.pop('SENTINEL_MODEL_ROOT',None);env.pop('SENTINEL_SCAN_CONTROL',None)
    cmd=[sys.executable,str(ROOT/'universal.py')]
    if a.trusted_project:
        if a.mode=='demo':p.error('Use static scan for harmless demo.')
        cmd=[sys.executable,str(ROOT/'scan_ai.py'),'--project',str(a.trusted_project.resolve()),'--trusted-local-models']
        if a.xai:cmd+=['--xai']
        cmd+=['desktop']
    elif a.xai:p.error('--xai requires --trusted-project')
    cmd += [mode,'--out',str(a.out.resolve())]
    if a.path:cmd+=['--path',str(Path(a.path).resolve())]
    if a.clamav:cmd+=['--clamav']
    if a.apk_manifest:cmd+=['--apk-manifest']
    if a.max_files is not None:cmd+=['--max-files',str(a.max_files)]
    return subprocess.call(cmd,cwd=ROOT,env=env)
if __name__=='__main__':
    try:sys.exit(main())
    except (OSError,ValueError,RuntimeError) as e:raise SystemExit(str(e))
