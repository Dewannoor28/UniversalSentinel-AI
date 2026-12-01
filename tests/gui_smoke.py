"""Run on a real Tk display (or Xvfb). No real malware."""
import sys,tempfile,os,json,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
os.environ['SENTINEL_PUBLIC']='1'
os.environ['SENTINEL_SOURCE_PREVIEW']='1'
import tkinter as tk
from desktop import App
with tempfile.TemporaryDirectory() as tmp:
    root=tk.Tk()
    app=App(root)
    app.root.set(tmp)
    app.mode.set('Safe demo');app.mode_changed()
    root.update()
    before=(root.winfo_width(),root.winfo_height())
    app.update_progress(dict(phase='discovering',done=100,total=None,elapsed=1,review=0,detection=0,incomplete=0,ai_evaluated=0,path='x'*5000))
    root.update()
    assert before==(root.winfo_width(),root.winfo_height()),'window resized during discovery'
    app.run()
    end=time.monotonic()+35
    while time.monotonic()<end and (app.busy or not app.report_view.rows):
        root.update();time.sleep(.05)
    assert not app.busy and sum(not r.get('archive_member') for r in app.report_view.rows)==5 and any(r.get('archive_member') for r in app.report_view.rows),'Safe demo did not load native report'
    assert app.tabs.index(app.tabs.select())==1,'Report did not open in app'
    assert before==(root.winfo_width(),root.winfo_height()),'window resized after scan'
    assert (app.report_dir/'recommendations.csv').is_file()
    assert app.report_view.advice(app.report_view.rows[0])['priority']=='Demo'
    root.destroy()
print('Native report and stable window smoke test passed')
