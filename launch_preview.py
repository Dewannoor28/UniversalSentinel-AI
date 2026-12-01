"""Create an isolated desktop preview environment and launch (no training or models)."""
import argparse, os, subprocess, sys, venv
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def run(args, **kwargs):
    subprocess.run([str(x) for x in args], cwd=ROOT, check=True, **kwargs)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group();g.add_argument('--build',action='store_true');g.add_argument('--self-test',action='store_true');g.add_argument('--installer',action='store_true')
    a=p.parse_args()
    if sys.version_info[:2] != (3,12):
        raise SystemExit('Use Python 3.12 with Tk support (see README).')
    if a.installer and os.name!='nt':raise SystemExit('--installer requires Windows and Inno Setup 6.')
    try:import tkinter
    except ImportError:raise SystemExit('Tkinter missing. Install the Tk package for your Python 3.12; see README.')
    envdir=ROOT/'.preview_env'; py=envdir/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
    if not py.is_file(): venv.EnvBuilder(with_pip=True).create(envdir)
    if not (envdir/'.deps-ready').is_file():
        run([py,'-m','pip','install','-r',ROOT/'requirements-release.txt']);run([py,'-m','pip','check']);(envdir/'.deps-ready').touch()
    if a.build or a.installer:
        run([py,ROOT/'build_release.py']+(['--installer'] if a.installer else []));return
    if a.self_test:
        for f in ('test_gui.py','test_public_release.py','test_sentinel.py','test_universal.py','test_v10_coverage.py','test_source_preview.py'):
            run([py,'-m','unittest','discover','-s','tests','-p',f])
        return
    env=os.environ.copy();env['SENTINEL_SOURCE_PREVIEW']='1';env.pop('SENTINEL_MODEL_ROOT',None);env.pop('SENTINEL_TRUST_CONFIRMED',None)
    run([py,ROOT/'public_gui.py'],env=env)

if __name__=='__main__':
    try:main()
    except subprocess.CalledProcessError as e:raise SystemExit(e.returncode)
