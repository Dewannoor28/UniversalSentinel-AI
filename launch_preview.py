"""Launch the desktop static scanner with any compatible Python 3.10+."""
import argparse, hashlib, os, subprocess, sys, venv
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def run(args, **kwargs):
    subprocess.run([str(x) for x in args], cwd=ROOT, check=True, **kwargs)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group()
    g.add_argument('--build',action='store_true')
    g.add_argument('--self-test',action='store_true')
    g.add_argument('--installer',action='store_true')
    g.add_argument('--apk-tools',action='store_true',help='Install optional APK manifest decoder, then launch')
    g.add_argument('--gui-tools',action='store_true',help='Install optional native drag-and-drop and OS credential support')
    a=p.parse_args()
    if sys.version_info.major!=3 or sys.version_info.minor<10:
        raise SystemExit('Use Python 3.10 or newer with Tk support. See README.')
    if a.installer and os.name!='nt':raise SystemExit('--installer requires Windows and Inno Setup 6.')
    try:import tkinter
    except ImportError:raise SystemExit('Tkinter missing. Install Tk for your current Python, e.g. sudo apt install python3-tk on Kali. See README.')
    # Basic static scanning uses the standard library. No pip or Internet needed.
    # Optional packages are isolated by Python version; never reuse another version's environment.
    envdir=ROOT/('.preview_env-'+str(sys.version_info.major)+'.'+str(sys.version_info.minor))
    py=envdir/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
    if a.build or a.installer or a.apk_tools or a.gui_tools:
        if a.gui_tools:
            try:
                if not py.is_file():venv.EnvBuilder(with_pip=True).create(envdir)
                run([py,'-m','pip','install','tkinterdnd2>=0.4,<1','keyring>=25,<27'])
                run([py,'-m','pip','check'])
            except (OSError,RuntimeError,subprocess.CalledProcessError) as e:
                print('Optional GUI tools unavailable; continuing with Browse and session-only API:',type(e).__name__,flush=True)
        elif not py.is_file():venv.EnvBuilder(with_pip=True).create(envdir)
        if a.gui_tools:pass
        elif a.apk_tools:
            run([py,'-m','pip','install','androguard>=4.1,<5'])
            run([py,'-m','pip','check'])
        else:
            req=ROOT/'requirements-release.txt'; stamp=envdir/('.deps-'+hashlib.sha256(req.read_bytes()).hexdigest()[:16])
            if not stamp.exists():
                run([py,'-m','pip','install','-r',req]);run([py,'-m','pip','check']);stamp.touch()
            run([py,ROOT/'build_release.py']+(['--installer'] if a.installer else []));return
    if a.self_test:
        for f in ('test_gui.py','test_public_release.py','test_sentinel.py','test_universal.py','test_coverage.py','test_source_preview.py','test_report_advice.py','test_reputation.py','test_web.py','test_combined_reputation.py'):
            run([sys.executable,'-m','unittest','discover','-s','tests','-p',f])
        return
    env=os.environ.copy();env['SENTINEL_SOURCE_PREVIEW']='1';env.pop('SENTINEL_MODEL_ROOT',None);env.pop('SENTINEL_TRUST_CONFIRMED',None)
    chosen=sys.executable
    if py.is_file():
        probe=subprocess.run([str(py),'-c','import tkinter,sys; assert sys.version_info[:2]=='+repr(sys.version_info[:2])],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        if probe.returncode==0:chosen=py
    # Reuse a working older environment if it already contains the optional decoder.
    legacy=ROOT/'.preview_env'/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
    if chosen==sys.executable and legacy.is_file():
        probe=subprocess.run([str(legacy),'-c','import tkinter,androguard,sys; assert sys.version_info[:2]=='+repr(sys.version_info[:2])],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        if probe.returncode==0:chosen=legacy
    run([chosen,ROOT/'public_gui.py'],env=env)

if __name__=='__main__':
    try:main()
    except subprocess.CalledProcessError as e:raise SystemExit(e.returncode)
    except (OSError,RuntimeError) as e:raise SystemExit('Setup error: '+str(e))
