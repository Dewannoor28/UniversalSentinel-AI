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
    sample=Path(tmp)/'test.apk';sample.write_bytes(b'harmless fixture')
    app.select_targets([str(sample)])
    assert app.mode.get()=='Custom file / folder' and app.selected_targets==[str(sample)]
    app.tabs.select(2);root.update();assert app.api_settings.winfo_viewable()
    assert not app.api_settings.enabled.get()
    app.tabs.select(0);app.mode.set('Safe demo');app.mode_changed()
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
    root.update_idletasks()
    assert app.report_view.tree.winfo_height()>=100, 'Report table is clipped'
    assert app.report_view.text.winfo_height()>=65, 'Evidence panel is clipped'
    app.report_view.tree.selection_set(app.report_view.tree.get_children()[-1]);app.report_view.detail()
    assert app.report_view.selected_path.get()!='—'
    app.tabs.select(0);root.update();app.open_latest();root.update()
    assert app.tabs.index(app.tabs.select())==1
    app.report_view.expand_detail();root.update()
    dialogs=[w for w in app.report_view.winfo_children() if isinstance(w,tk.Toplevel)]
    assert dialogs and dialogs[0].winfo_viewable(), 'Full evidence window did not open'
    dialogs[0].destroy()
    assert (app.report_dir/'recommendations.csv').is_file()
    assert app.report_view.advice(app.report_view.rows[0])['priority']=='Demo'
    from unittest.mock import patch
    with patch('desktop.webbrowser.open') as opened:
        app.open_web_view();root.update();assert app.web_session and app.web_dialog.winfo_viewable()
        opened.assert_called_once_with(app.web_session.url)
        assert app.stop_web_view() and app.web_session is None
    root.destroy()
print('Native report and stable window smoke test passed')
