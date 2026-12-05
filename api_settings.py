"""Session settings for optional, authorized hash reputation."""
import os, tkinter as tk, threading, queue, json
from pathlib import Path
from tkinter import ttk,messagebox
from gui_extras import load_key,save_key,forget_key
from combined_reputation import valid_key,test_connection
class APISettings(ttk.Frame):
    def __init__(self,parent,run_latest):
        super().__init__(parent,padding=18)
        self.key=tk.StringVar(value=os.getenv('VT_API_KEY') or load_key())
        self.enabled=tk.BooleanVar(value=False);self.consent=tk.BooleanVar(value=False)
        self.remember=tk.BooleanVar(value=False);self.scope=tk.StringVar(value='review')
        self.limit=tk.StringVar(value='4');self.status=tk.StringVar(value='Optional · disabled until explicitly enabled')
        self.q=queue.Queue();self.testing=False
        self.pref=Path.home()/'.universalsentinel-reputation'/'gui_settings.json'
        try:
            saved=json.loads(self.pref.read_text(encoding='utf8'))
            if self.key.get() and saved.get('remember') is True:
                self.remember.set(True);self.enabled.set(saved.get('enabled') is True);self.consent.set(saved.get('consent') is True)
                self.limit.set(str(min(500,max(0,int(saved.get('limit',4))))));self.scope.set('all' if saved.get('scope')=='all' else 'review')
                self.status.set('Saved local preferences loaded · '+('automatic lookup enabled' if self.enabled.get() else 'disabled'))
        except (OSError,ValueError,TypeError,AttributeError):pass
        ttk.Label(self,text='VirusTotal · external hash reputation',style='Section.TLabel').pack(anchor='w')
        ttk.Label(self,text='Local scanning works without an API key. Only SHA-256 hashes leave this device; no file uploads.',wraplength=720).pack(anchor='w',pady=8)
        ttk.Checkbutton(self,text='Enable automatic reputation after local scans',variable=self.enabled).pack(anchor='w')
        ttk.Checkbutton(self,text='I authorize hash disclosure and my use complies with the API terms (public API: non-commercial only)',variable=self.consent).pack(anchor='w',pady=6)
        ttk.Label(self,text='API key (masked)').pack(anchor='w')
        ttk.Entry(self,textvariable=self.key,show='*',width=65).pack(anchor='w',fill='x',pady=(0,6))
        ttk.Checkbutton(self,text='Remember using the OS credential store (if available)',variable=self.remember).pack(anchor='w')
        ttk.Label(self,text='Maximum new requests per scan (0–500; provider limits still apply)').pack(anchor='w',pady=(10,2))
        ttk.Spinbox(self,from_=0,to=500,textvariable=self.limit,width=8).pack(anchor='w')
        ttk.Label(self,text='Lookup selection').pack(anchor='w',pady=(10,2))
        ttk.Radiobutton(self,text='Review / high-priority files first (custom file scans include input files)',value='review',variable=self.scope).pack(anchor='w')
        ttk.Radiobutton(self,text='All recorded hashes, within quota',value='all',variable=self.scope).pack(anchor='w')
        ttk.Label(self,text='Cache and local rolling quota are always active. No key rotation. Actual remaining provider quota is not known.',wraplength=720,style='Muted.TLabel').pack(anchor='w',pady=8)
        bar=ttk.Frame(self);bar.pack(fill='x')
        ttk.Button(bar,text='Apply settings',command=self.apply).pack(side='left',padx=(0,6))
        self.test_btn=ttk.Button(bar,text='Test connection',command=self.test);self.test_btn.pack(side='left',padx=(0,6))
        ttk.Button(bar,text='Check latest report',command=run_latest).pack(side='left',padx=(0,6))
        ttk.Button(bar,text='Forget saved key',command=self.forget).pack(side='left')
        ttk.Label(self,textvariable=self.status,wraplength=720).pack(anchor='w',pady=10)
        self.after(150,self.poll)
    def config(self,custom=False,force=False):
        if not self.enabled.get() and not force:return None
        key=self.key.get().strip()
        if not self.consent.get():raise ValueError('Confirm authorized hash disclosure and API terms first.')
        if not valid_key(key):raise ValueError('Enter a valid 64-character hexadecimal API key.')
        limit=int(self.limit.get())
        if not 0<=limit<=500:raise ValueError('Request limit must be 0–500.')
        return key,limit,'all' if custom else self.scope.get()
    def apply(self):
        try:
            if self.enabled.get() or self.remember.get():self.config(force=True)
            if self.remember.get():
                save_key(self.key.get().strip())
                self.pref.parent.mkdir(parents=True,exist_ok=True)
                self.pref.write_text(json.dumps({'remember':True,'enabled':self.enabled.get(),'consent':self.consent.get(),'limit':int(self.limit.get()),'scope':self.scope.get()}),encoding='utf8')
            else:
                self.pref.unlink(missing_ok=True)
            self.status.set('Applied · '+('automatic lookup enabled' if self.enabled.get() else 'automatic lookup disabled'))
        except Exception as e:self.status.set(str(e))
    def forget(self):
        self.key.set('');self.enabled.set(False);self.remember.set(False)
        try:self.pref.unlink(missing_ok=True);forget_key();self.status.set('Local credential removed. Environment variables, if set, are separate.')
        except Exception:self.status.set('Session key cleared; OS credential store unavailable.')
    def test(self):
        if self.testing:return
        try:key,_,_=self.config(force=True)
        except Exception as e:self.status.set(str(e));return
        self.testing=True;self.test_btn.configure(state='disabled');self.status.set('Testing fixed harmless hash; consumes up to one request…')
        def work():
            try:r=test_connection(key);self.q.put('Connection: '+str(r['status'])+(' (authenticated report found)' if r['status']=='found' else ' (not proof of successful authentication)'))
            except Exception as e:self.q.put('Connection failed: '+type(e).__name__)
        threading.Thread(target=work,daemon=True).start()
    def poll(self):
        try:self.status.set(self.q.get_nowait());self.testing=False;self.test_btn.configure(state='normal')
        except queue.Empty:pass
        self.after(150,self.poll)
