"""UniversalSentinel: local desktop GUI; scanner runs in the original trusted Python environment."""
import os, sys, subprocess, threading, queue, json, platform, re, webbrowser, tempfile, time, csv
from pathlib import Path
import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk, filedialog, messagebox
from report_view import ReportView
from gui_extras import make_root, register_drop
from api_settings import APISettings

HOME = Path(sys.executable if getattr(sys,'frozen',False) else __file__).resolve().parent
PUBLIC = os.environ.get('SENTINEL_PUBLIC') == '1'
SOURCE_PREVIEW = PUBLIC and not getattr(sys,'frozen',False) and os.environ.get('SENTINEL_SOURCE_PREVIEW') == '1'
PUBLIC_HOME = HOME
if PUBLIC and sys.platform == 'darwin' and HOME.name == 'MacOS' and HOME.parent.name == 'Contents':
    PUBLIC_HOME = HOME.parent.parent.parent
MODEL_PACK = PUBLIC_HOME / 'model_pack'
PUBLIC_AI = PUBLIC and not SOURCE_PREVIEW and (MODEL_PACK / 'release_manifest.json').is_file()
DEFAULT = Path(os.environ.get('SENTINEL_PROJECT', r'D:\UniversalSentinel_AI' if os.name=='nt' else str(Path.home()/'UniversalSentinel_AI')))
MODES = {'Quick scan':('desktop','quick'),'Deep scan':('desktop','deep'),'Bounded system scan':('desktop','full'),'Browser security':('desktop','browser'),'Startup inspection':('desktop','startup'),'Custom file / folder':('desktop','folder'),'Software inventory':('desktop','inventory'),'Safe demo':('desktop','demo'),'Android USB':('android','--device'),'Android existing root':('android','--device','--root'),'APK folder':('android','--folder'),'AI compatibility':('check',)}

BN_MODES=dict(zip(MODES,['দ্রুত স্ক্যান','বিস্তারিত স্ক্যান','সীমাবদ্ধ সিস্টেম স্ক্যান','ব্রাউজার নিরাপত্তা','স্টার্টআপ পরীক্ষা','নির্দিষ্ট ফাইল / ফোল্ডার','সফটওয়্যার তালিকা','নিরাপদ ডেমো','Android USB','Android বিদ্যমান রুট','APK ফোল্ডার','AI সামঞ্জস্য পরীক্ষা']))

if PUBLIC and not PUBLIC_AI:
    MODES.pop('AI compatibility', None)
    BN_MODES.pop('AI compatibility', None)

def worker_python(root):
    p=Path(root)/'env_v5'/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
    if p.is_file(): return p
    if not getattr(sys,'frozen',False): return Path(sys.executable)
    raise ValueError('Compatible Python environment not found. Choose the original model project folder.')

def build_command(root,mode,path='',trusted=False,xai=True,clam=False,limit=None):
    root=Path(root).resolve(); args=list(MODES[mode]); kind=args[0]
    if kind=='check' and not trusted: raise ValueError('Enable only your own locally trained models to check compatibility.')
    if limit is None: limit=0 if mode in ('Custom file / folder','Bounded system scan','Deep scan') else 10000
    if int(limit)<0: raise ValueError('File limit must be nonnegative (0 = unlimited).')
    if SOURCE_PREVIEW:
        if trusted: raise ValueError('This source preview has no bundled AI models.')
        cmd=[sys.executable,'-u',str(HOME/'scan_ai.py'),'--project',str(root)]
    elif PUBLIC:
        worker = PUBLIC_HOME / 'worker' / ('sentinel-worker.exe' if os.name == 'nt' else 'sentinel-worker')
        if not worker.is_file(): raise ValueError('Bundled scan worker missing. Reinstall or extract the entire package.')
        if trusted and not PUBLIC_AI: raise ValueError('This edition has no bundled AI models.')
        cmd=[str(worker),'--project',str(root)]
    else:
        if not (HOME/'scan_ai.py').is_file(): raise ValueError('Keep this launcher beside scan_ai.py and the other source files.')
        cmd=[str(worker_python(root)), '-u', str(HOME/'scan_ai.py'),'--project',str(root)]
    if trusted: cmd+=['--trusted-local-models']; cmd+=['--xai'] if xai else []
    if kind=='desktop':
        args+=['--out',str(root/'Scan_Reports'/'Desktop'),'--max-files',str(limit)]
        if mode=='Custom file / folder':
            targets=path if isinstance(path,(list,tuple)) else [path]
            if not targets or any(not x or not Path(x).expanduser().exists() for x in targets): raise ValueError('Select existing files or folders.')
            for x in targets:args+=['--path',str(Path(x).expanduser().resolve())]
        if mode not in ('Safe demo','Software inventory'): args+=['--apk-manifest']
    elif kind=='android':
        if mode=='APK folder':
            p=Path(path).expanduser();
            if not path or not p.is_dir(): raise ValueError('Select an existing APK folder.')
            args+=[str(p.resolve())]
        args+=['--out',str(root/'Scan_Reports'/'Android')]
    if clam and kind!='check' and mode not in ('Safe demo','Software inventory'): args+=['--clamav']
    return cmd+args

class App:
    def __init__(self,win):
        self.win=win; win.title('UniversalSentinel | Security Center' if PUBLIC else 'UniversalSentinel AI | Security Center'); win.geometry(f'{min(1200,win.winfo_screenwidth()-60)}x{min(810,win.winfo_screenheight()-100)}'); win.minsize(min(950,win.winfo_screenwidth()-60),min(650,win.winfo_screenheight()-100))
        self.q=queue.Queue(); self.proc=None; self.busy=False; self.latest=None; self.cancelled=False; self.report_dir=None; self.control=None; self.paused=False; self.active_mode=None; self.last_progress=None;self.selected_targets=[];self.vt_running=False;self.vt_cancel=threading.Event();self.vt_config=None;self.vt_path=None;self.web_session=None;self.web_dialog=None
        self.root=tk.StringVar(value=str(DEFAULT)); self.mode=tk.StringVar(value='Quick scan'); self.path=tk.StringVar(); self.trust=tk.BooleanVar(value=os.environ.get('SENTINEL_TRUST_CONFIRMED')=='1' and not PUBLIC); self.xai=tk.BooleanVar(value=not PUBLIC or PUBLIC_AI); self.clam=tk.BooleanVar(); self.limit=tk.StringVar(value='0'); self.progress_text=tk.StringVar(value='—\n—'); self.current_path=tk.StringVar(value='—'); self.report_path=tk.StringVar(value='—'); self.engine_text=tk.StringVar(value='—'); self.status=tk.StringVar(); self.count=tk.StringVar(value='—'); self.review=tk.StringVar(value='—'); self.detect=tk.StringVar(value='—'); self.cover=tk.StringVar(value='—')
        self.pref=Path.home()/'.universalsentinel_ui.json'; prefs={}
        try: prefs=json.loads(self.pref.read_text(encoding='utf-8'))
        except Exception: pass
        self.lang='bn' if prefs.get('lang')=='bn' else 'en'; self.dark=prefs.get('theme')=='dark'; self.labels=[]; self.style=ttk.Style(win); self.style.theme_use('clam')
        self.apply_theme(); outer=ttk.Frame(win,padding=(24,18)); outer.pack(fill='both',expand=True)
        head=ttk.Frame(outer); head.pack(fill='x'); brand=ttk.Frame(head); brand.pack(side='left',fill='x',expand=True)
        ttk.Label(brand,text='UniversalSentinel AI',style='Hero.TLabel').pack(anchor='w')
        self.label(brand,'Security center','নিরাপত্তা কেন্দ্র',style='Muted.TLabel').pack(anchor='w',pady=(3,0))
        ttk.Button(head,text='English / বাংলা',command=self.toggle_language).pack(side='right',padx=(8,0)); self.theme_button=self.button(head,'Dark mode','কালো থিম',self.toggle_theme); self.theme_button.pack(side='right'); self.button(head,'Web view','ওয়েব ভিউ',self.open_web_view).pack(side='right',padx=(0,8))
        ttk.Separator(outer).pack(fill='x',pady=15)
        stats=ttk.Frame(outer); stats.pack(fill='x')
        for i,(en,bn,var) in enumerate([('Scanned items','স্ক্যান করা ফাইল',self.count),('Review alerts','যাচাই প্রয়োজন',self.review),('Signature matches*','সিগনেচার মিল*',self.detect),('Coverage warnings*','অসম্পূর্ণ / সতর্কতা',self.cover)]):
            stats.columnconfigure(i,weight=1,uniform='stats'); card=ttk.Frame(stats,style='Card.TFrame',padding=(14,10)); card.grid(row=0,column=i,sticky='nsew',padx=(0,8 if i<3 else 0)); self.label(card,en,bn,style='Card.TLabel').pack(anchor='w'); ttk.Label(card,textvariable=var,style='Stat.TLabel',width=14,anchor='w').pack(anchor='w',pady=(4,0))
        self.tabs=ttk.Notebook(outer); self.tabs.pack(fill='both',expand=True,pady=(12,6)); body=ttk.Frame(self.tabs,padding=10); self.tabs.add(body,text=self.tr('Scan center','স্ক্যান কেন্দ্র')); body.columnconfigure(0,weight=2,minsize=390); body.columnconfigure(1,weight=3); body.rowconfigure(0,weight=1)
        left=ttk.Frame(body,padding=(0,0,18,0)); left.grid(row=0,column=0,sticky='nsew'); right=ttk.Frame(body); right.grid(row=0,column=1,sticky='nsew'); right.columnconfigure(0,weight=1,minsize=420); right.rowconfigure(1,weight=1)
        self.label(left,'Scan setup','স্ক্যান সেটআপ',style='Section.TLabel').pack(anchor='w',pady=(0,10))
        self.entry(left,'Report workspace' if PUBLIC else 'Model location (not scan target)','রিপোর্ট ফোল্ডার' if PUBLIC else 'মডেলের ঠিকানা (স্ক্যানের নয়)',self.root,lambda:self.choose(self.root,True)); self.label(left,'Scan mode','স্ক্যানের ধরন').pack(anchor='w',pady=(10,3)); self.modebox=ttk.Combobox(left,state='readonly'); self.modebox.pack(fill='x'); self.modebox.bind('<<ComboboxSelected>>',self.mode_selected); self.refresh_modes()
        self.pathframe=ttk.Frame(left); self.pathframe.pack(fill='x',pady=(4,0)); self.entry(self.pathframe,'Target path','স্ক্যানের ঠিকানা',self.path,lambda:self.choose(self.path,True)); self.button(self.pathframe,'Select files','ফাইল নির্বাচন',self.choose_files).pack(anchor='e',pady=3)
        self.drop_text=tk.StringVar(value='Drop files / folders here or browse')
        drop=ttk.Label(left,textvariable=self.drop_text,style='Card.TLabel',anchor='center',padding=(6,10));drop.pack(fill='x',pady=(8,0));self.drop_supported=register_drop(drop,self.select_targets)
        if not self.drop_supported:self.drop_text.set('Browse files / folders · drag-and-drop add-on not loaded')
        drop.bind('<Button-1>',lambda e:self.choose_files())
        self.path.trace_add('write',self.path_changed)
        self.limit_label=self.label(left,'Automatic coverage: no file cap for Custom / Full / Deep','কাস্টম / পূর্ণ / বিস্তারিত স্ক্যানে ফাইল সংখ্যা সীমা নেই',wraplength=370); self.limit_label.pack(anchor='w',pady=(9,3)); self.ai_check=self.check(left,'Enable trusted bundled AI' if PUBLIC else 'Trust my locally trained models','বিশ্বস্ত AI মডেল ব্যবহার' if PUBLIC else 'নিজের প্রশিক্ষিত মডেল ব্যবহার',self.trust); self.ai_check.pack(anchor='w',pady=(10,0)); self.xai_check=self.check(left,'Explain AI review alerts (XAI)','AI ফলাফল ব্যাখ্যা (XAI)',self.xai); self.xai_check.pack(anchor='w'); self.check(left,'Use installed ClamAV (optional)','ClamAV ব্যবহার (ঐচ্ছিক)',self.clam).pack(anchor='w'); self.label(left,'Read-only scan. No uploads or deletion. *Review evidence.','শুধু পড়ার অনুমতি। আপলোড বা ফাইল মুছবে না। *প্রমাণ যাচাই করুন।',style='Muted.TLabel',wraplength=375).pack(anchor='w',pady=10)
        if PUBLIC and not PUBLIC_AI:
            self.ai_check.configure(state='disabled'); self.xai_check.configure(state='disabled'); self.trust.set(False); self.xai.set(False)
            self.label(left,'Static preview: no trained AI models included.','স্ট্যাটিক সংস্করণ: প্রশিক্ষিত AI মডেল নেই।',style='Muted.TLabel',wraplength=375).pack(anchor='w')
        buttons=ttk.Frame(left); buttons.pack(fill='x'); self.start=ttk.Button(buttons,style='Accent.TButton',command=self.run); self.start.pack(side='left',fill='x',expand=True); self.stop=self.button(buttons,'Stop','বন্ধ করুন',self.cancel,state='disabled'); self.stop.pack(side='left',padx=(6,0)); self.pause_btn=self.button(buttons,'Pause','বিরতি',self.pause_scan,state='disabled'); self.pause_btn.pack(side='left',padx=(6,0))
        self.label(right,'Live activity','লাইভ কার্যক্রম',style='Section.TLabel').grid(row=0,column=0,sticky='w',pady=(0,10)); logframe=ttk.Frame(right); logframe.grid(row=1,column=0,sticky='nsew'); logframe.rowconfigure(0,weight=1); logframe.columnconfigure(0,weight=1)
        self.log=tk.Text(logframe,wrap='word',height=10,width=35,relief='flat',padx=14,pady=14,font=('TkFixedFont',10),state='disabled',highlightthickness=1); self.log.grid(row=0,column=0,sticky='nsew'); scroll=ttk.Scrollbar(logframe,command=self.log.yview); scroll.grid(row=0,column=1,sticky='ns'); self.log['yscrollcommand']=scroll.set
        self.progress=ttk.Progressbar(right,mode='indeterminate',value=0); self.progress.grid(row=2,column=0,sticky='ew',pady=(8,4))
        details=ttk.Frame(right);details.grid(row=3,column=0,sticky='ew');details.columnconfigure(0,weight=1)
        ttk.Label(details,textvariable=self.status,style='Muted.TLabel',width=52,anchor='w').pack(fill='x')
        ttk.Label(details,textvariable=self.progress_text,width=52,anchor='w').pack(fill='x',pady=2)
        ttk.Label(details,textvariable=self.engine_text,style='Muted.TLabel',width=52,anchor='w').pack(fill='x')
        ttk.Entry(details,textvariable=self.current_path,state='readonly',width=52).pack(fill='x',pady=2)
        self.label(details,'Report location (select / copy)','রিপোর্টের ঠিকানা (কপি করা যাবে)').pack(anchor='w',pady=(4,0)); ttk.Entry(details,textvariable=self.report_path,state='readonly').pack(fill='x')
        actions=ttk.Frame(right); actions.grid(row=4,column=0,sticky='ew',pady=(6,0));
        self.button(actions,'Security report','নিরাপত্তা রিপোর্ট',self.open_latest).grid(row=0,column=0,sticky='ew',padx=2,pady=2)
        self.button(actions,'Report folder','রিপোর্ট ফোল্ডার',self.open_report_folder).grid(row=0,column=1,sticky='ew',padx=2,pady=2)
        self.button(actions,'Incomplete / Skipped','অসম্পূর্ণ / বাদ পড়া',self.open_issues).grid(row=1,column=0,sticky='ew',padx=2,pady=2)
        self.button(actions,'Scan history','স্ক্যানের ইতিহাস',self.history).grid(row=1,column=1,sticky='ew',padx=2,pady=2)
        for i in range(2):actions.columnconfigure(i,weight=1)
        report_page=ttk.Frame(self.tabs,padding=(10,6));self.tabs.add(report_page,text=self.tr('Security report','নিরাপত্তা রিপোর্ট'))
        report_actions=ttk.Frame(report_page);report_actions.pack(fill='x',pady=(0,4))
        self.button(report_actions,'Back to scan','স্ক্যান কেন্দ্রে ফিরুন',lambda:self.tabs.select(0)).pack(side='left',padx=(0,6))
        self.button(report_actions,'Report folder','রিপোর্ট ফোল্ডার',self.open_report_folder).pack(side='left',padx=(0,6))
        self.button(report_actions,'Incomplete / Skipped','অসম্পূর্ণ / বাদ পড়া',self.open_issues).pack(side='left',padx=(0,6))
        self.button(report_actions,'Scan history','স্ক্যানের ইতিহাস',self.history).pack(side='left')
        self.report_view=ReportView(report_page);self.report_view.pack(fill='both',expand=True)
        self.api_settings=APISettings(self.tabs,self.vt_latest);self.tabs.add(self.api_settings,text=self.tr('API settings','API সেটিংস'))
        ttk.Separator(outer).pack(fill='x',pady=(4,8)); self.label(outer,'Local analysis  •  '+platform.system()+'  •  No indicators is not a safety guarantee.','স্থানীয় বিশ্লেষণ  •  '+platform.system()+'  •  কোনো সংকেত না পাওয়া নিরাপত্তার নিশ্চয়তা নয়।',style='Muted.TLabel').pack(anchor='w')
        self.mode_changed(); self.apply_theme(); self.status.set(self.tr('Ready · no scan running','প্রস্তুত · কোনো স্ক্যান চলছে না')); self.write(self.tr('Static preview: start with Safe demo. Android USB requires authorized ADB.','স্ট্যাটিক সংস্করণ: নিরাপদ ডেমো দিয়ে শুরু করুন। Android USB-তে অনুমোদিত ADB প্রয়োজন।') if PUBLIC and not PUBLIC_AI else self.tr('Start with AI compatibility, then Safe demo. Android USB requires authorized ADB.','প্রথমে AI সামঞ্জস্য পরীক্ষা, তারপর নিরাপদ ডেমো চালান। Android USB-তে অনুমোদিত ADB প্রয়োজন।')); win.protocol('WM_DELETE_WINDOW',self.close); win.after(100,self.poll)
    def tr(self,en,bn): return bn if self.lang=='bn' else en
    def label(self,p,en,bn,**kw):
        w=ttk.Label(p,text=self.tr(en,bn),**kw); self.labels.append((w,en,bn)); return w
    def button(self,p,en,bn,cmd,**kw):
        w=ttk.Button(p,text=self.tr(en,bn),command=cmd,**kw); self.labels.append((w,en,bn)); return w
    def check(self,p,en,bn,var):
        w=ttk.Checkbutton(p,text=self.tr(en,bn),variable=var); self.labels.append((w,en,bn)); return w
    def entry(self,parent,en,bn,var,browse):
        self.label(parent,en,bn).pack(anchor='w'); f=ttk.Frame(parent); f.pack(fill='x'); ttk.Entry(f,textvariable=var).pack(side='left',fill='x',expand=True); self.button(f,'Browse','বাছাই',browse).pack(side='left',padx=(5,0))
    def refresh_modes(self):
        self.modebox.configure(values=[self.tr('Full system scan (system drive)' if k=='Bounded system scan' else k,'পূর্ণ সিস্টেম ড্রাইভ স্ক্যান' if k=='Bounded system scan' else BN_MODES[k]) for k in MODES]); self.modebox.current(list(MODES).index(self.mode.get()))
    def mode_selected(self,event=None):
        i=self.modebox.current()
        if i>=0: self.mode.set(list(MODES)[i]); self.mode_changed()
    def save_prefs(self):
        try:self.pref.write_text(json.dumps({'lang':self.lang,'theme':'dark' if self.dark else 'light'}),encoding='utf-8')
        except OSError:pass
    def toggle_language(self):
        self.lang='bn' if self.lang=='en' else 'en'
        for w,en,bn in self.labels:w.configure(text=self.tr(en,bn))
        self.refresh_modes(); self.mode_changed(); self.tabs.tab(0,text=self.tr('Scan center','স্ক্যান কেন্দ্র')); self.tabs.tab(1,text=self.tr('Security report','নিরাপত্তা রিপোর্ট')); self.tabs.tab(2,text=self.tr('API settings','API সেটিংস')); self.apply_theme(); self.save_prefs()
        if not self.busy:self.status.set(self.tr('Ready · review the activity log','প্রস্তুত · কার্যক্রমের লগ দেখুন'))
    def toggle_theme(self):self.dark=not self.dark; self.apply_theme(); self.save_prefs()
    def apply_theme(self):
        bg,panel,ink,muted,line,hover,field=('#101010','#1b1b1b','#f5f5f5','#bcbcbc','#383838','#343434','#181818') if self.dark else ('#ffffff','#f5f5f5','#141414','#626262','#d4d4d4','#e7e7e7','#ffffff')
        fgbutton,bgbutton=('#111111','#ffffff') if self.dark else ('#ffffff','#111111')
        family='Nirmala UI' if os.name=='nt' and self.lang=='bn' else ('Noto Sans Bengali' if self.lang=='bn' and 'Noto Sans Bengali' in tkfont.families() else 'TkDefaultFont')
        self.win.configure(bg=bg); self.win.option_add('*TCombobox*Listbox.background',field); self.win.option_add('*TCombobox*Listbox.foreground',ink); self.win.option_add('*TCombobox*Listbox.selectBackground',bgbutton); self.win.option_add('*TCombobox*Listbox.selectForeground',fgbutton)
        st=self.style; st.configure('.',background=bg,foreground=ink,font=(family,10),bordercolor=line,lightcolor=line,darkcolor=line); st.configure('TFrame',background=bg); st.configure('Card.TFrame',background=panel); st.configure('Card.TLabel',background=panel,foreground=muted); st.configure('Muted.TLabel',foreground=muted); st.configure('Hero.TLabel',font=(family,24,'bold')); st.configure('Section.TLabel',font=(family,13,'bold')); st.configure('Stat.TLabel',background=panel,foreground=ink,font=(family,19,'bold')); st.configure('TButton',background=panel,foreground=ink,padding=(10,7),relief='flat'); st.map('TButton',background=[('active',hover),('disabled',panel)],foreground=[('disabled',muted)]); st.configure('Accent.TButton',background=bgbutton,foreground=fgbutton,font=(family,11,'bold')); st.map('Accent.TButton',background=[('disabled',panel),('active','#666666')],foreground=[('disabled',muted),('active','#ffffff')]); st.configure('TCheckbutton',background=bg,foreground=ink,indicatorcolor=field); st.map('TCheckbutton',background=[('active',bg)],indicatorcolor=[('selected',muted)]); st.configure('TEntry',fieldbackground=field,foreground=ink,insertcolor=ink,padding=5); st.configure('TCombobox',fieldbackground=field,foreground=ink,arrowcolor=ink,padding=5); st.map('TCombobox',fieldbackground=[('readonly',field)],foreground=[('readonly',ink)]); st.configure('Horizontal.TProgressbar',troughcolor=panel,background=ink); st.configure('TSeparator',background=line); st.configure('Vertical.TScrollbar',background=panel,troughcolor=field,arrowcolor=ink); st.map('Vertical.TScrollbar',background=[('active',hover)])
        if hasattr(self,'log'):self.log.configure(bg=panel,fg=ink,insertbackground=ink,highlightbackground=line,highlightcolor=line,font=(family,10))
        if hasattr(self,'report_view'):self.report_view.text.configure(bg=panel,fg=ink,insertbackground=ink,font=(family,11)); st.configure('Treeview',background=field,fieldbackground=field,foreground=ink,rowheight=max(24,int(tkfont.nametofont('TkDefaultFont').metrics('linespace')*1.45))); st.configure('Treeview.Heading',background=panel,foreground=ink,font=(family,10,'bold')); st.map('Treeview',background=[('selected',bgbutton)],foreground=[('selected',fgbutton)])
        if hasattr(self,'theme_button'):self.theme_button.configure(text=self.tr('Light mode','সাদা থিম') if self.dark else self.tr('Dark mode','কালো থিম'))
    def path_changed(self,*args):
        self.selected_targets=[]
    def choose(self,var,folder):
        p=filedialog.askdirectory() if folder else filedialog.askopenfilename()
        if p:var.set(p)
    def choose_files(self):
        if self.busy or self.vt_running:return
        paths=filedialog.askopenfilenames()
        if paths:self.select_targets(paths)
    def select_targets(self,paths):
        if self.busy or self.vt_running:return
        paths=list(dict.fromkeys(str(Path(x).expanduser()) for x in paths if x))
        if not paths or any(not Path(x).exists() for x in paths):messagebox.showerror('Scan input','Select existing local files or folders.');return
        self.mode.set('Custom file / folder');self.refresh_modes();self.mode_changed()
        self.path.set(paths[0] if len(paths)==1 else str(len(paths))+' selected targets (edit to replace)');self.selected_targets=paths
        self.drop_text.set(str(len(paths))+' target(s) selected · press Start scan')
    def mode_changed(self):
        if hasattr(self,'limit_label'):
            if self.mode.get() in ('Custom file / folder','APK folder'):
                self.pathframe.pack(fill='x',pady=(4,0),before=self.limit_label)
            else: self.pathframe.pack_forget()
        if hasattr(self,'limit_label'):
            m=self.mode.get()
            self.limit_label.configure(text=self.tr('Automatic: all eligible files' if m in ('Custom file / folder','Bounded system scan','Deep scan','APK folder','Android USB','Android existing root') else 'Quick / focused scan: up to 10,000 files; remaining paths reported','স্বয়ংক্রিয়: যোগ্য সব ফাইল' if m in ('Custom file / folder','Bounded system scan','Deep scan','APK folder','Android USB','Android existing root') else 'দ্রুত স্ক্যান: সর্বোচ্চ ১০,০০০; বাকি ফাইল রিপোর্টে থাকবে'))
        self.start.configure(text=self.tr('Run compatibility check','সামঞ্জস্য পরীক্ষা') if self.mode.get()=='AI compatibility' else self.tr('Start scan','স্ক্যান শুরু')) if hasattr(self,'start') else None
    def write(self,s):
        self.log.configure(state='normal'); self.log.insert('end',s.rstrip()+'\n');
        if int(self.log.index('end-1c').split('.')[0])>5000:self.log.delete('1.0','1001.0')
        self.log.see('end'); self.log.configure(state='disabled')
    def run(self):
        if self.busy or self.vt_running:return
        mode=self.mode.get()
        if mode not in ('Safe demo','AI compatibility') and not messagebox.askyesno(self.tr('Authorization','অনুমতি'),self.tr('Scan only your own or explicitly authorized device/files?','শুধু নিজের বা অনুমোদিত ডিভাইস ও ফাইল স্ক্যান করবেন?')+ (self.tr('\nUse existing approved root only?','\nশুধু বিদ্যমান অনুমোদিত রুট ব্যবহার করবেন?') if mode=='Android existing root' else '')):return
        if PUBLIC_AI and self.trust.get() and not getattr(self,'bundle_consent',False):
            if not messagebox.askyesno(self.tr('Trust bundled model files?','মডেল ফাইল বিশ্বাস করেন?'),self.tr('Only enable models from a publisher you trust. Bundled joblib files can execute code. Continue?','শুধু বিশ্বস্ত প্রকাশকের মডেল চালান। joblib ফাইল কোড চালাতে পারে। চালাবেন?')): return
            self.bundle_consent=True
        try: cmd=build_command(self.root.get(),mode,self.selected_targets if mode=='Custom file / folder' and self.selected_targets else self.path.get(),self.trust.get(),self.xai.get(),self.clam.get(),None)
        except Exception as e: messagebox.showerror(self.tr('Setup required','সেটআপ প্রয়োজন'),str(e)); return
        self.vt_config=None
        if mode not in ('Safe demo','AI compatibility','Software inventory'):
            try:self.vt_config=self.api_settings.config(custom=mode=='Custom file / folder')
            except Exception as e:self.write('VirusTotal disabled for this scan: '+str(e));self.api_settings.status.set(str(e))
        self.latest=None; self.report_dir=None; self.report_path.set('—'); self.cancelled=False; self.paused=False; self.active_mode=mode; self.last_progress=None; self.busy=True; self.report_view.reset(); self.tabs.select(0)
        fd,control=tempfile.mkstemp(prefix='us_scan_',suffix='.control');os.close(fd);self.control=Path(control);self.control.write_text('run',encoding='utf8')
        self.start.configure(state='disabled'); self.stop.configure(state='normal'); self.pause_btn.configure(state='normal' if mode!='AI compatibility' else 'disabled');self.pause_btn.configure(text=self.tr('Pause','বিরতি'));self.progress.configure(mode='indeterminate');self.progress.start(80)
        self.status.set(self.tr('Discovering / preparing…','ফাইল খোঁজা / প্রস্তুতি…'));self.count.set('—');self.review.set('—');self.detect.set('—');self.cover.set('—');self.progress_text.set('—\n—');self.current_path.set('—');self.engine_text.set('AI requested (verified results shown during scan)' if self.trust.get() else 'AI OFF');self.write('\n── '+mode+' ──');root=str(Path(self.root.get()).resolve());threading.Thread(target=self.worker,args=(cmd,root),daemon=True).start()
    def worker(self,cmd,root):
        try:
            env=os.environ.copy(); env['SENTINEL_PROJECT']=root; env['PYTHONIOENCODING']='utf-8'; env['PYTHONUNBUFFERED']='1'; env['SENTINEL_SCAN_CONTROL']=str(self.control)
            if PUBLIC:
                env.pop('SENTINEL_MODEL_ROOT',None)
                if PUBLIC_AI: env['SENTINEL_MODEL_ROOT']=str(MODEL_PACK)
                env['PYINSTALLER_RESET_ENVIRONMENT']='1'
            # PyInstaller modifies the dynamic-library search path; restore the host path for external Python.
            if getattr(sys,'frozen',False):
                if os.name=='nt':
                    import ctypes; ctypes.windll.kernel32.SetDllDirectoryW(None)
                elif 'LD_LIBRARY_PATH_ORIG' in env: env['LD_LIBRARY_PATH']=env['LD_LIBRARY_PATH_ORIG']
                else: env.pop('LD_LIBRARY_PATH',None)
            self.proc=subprocess.Popen(cmd,cwd=PUBLIC_HOME if PUBLIC else HOME,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,text=True,encoding='utf-8',errors='replace',creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            if self.cancelled and self.active_mode=='AI compatibility': self.proc.terminate()
            for line in self.proc.stdout: self.q.put(('line',line))
            self.q.put(('done',self.proc.wait()))
        except Exception as e:self.q.put(('line',str(e))); self.q.put(('done',1))
    def update_progress(self,d):
        self.last_progress=d; phase=d['phase']; done=d['done']; total=d['total']; eta=d.get('eta'); elapsed=d.get('elapsed',0)
        def duration(n):
            if n is None:return '—'
            n=int(max(0,n));return f'{n//3600:02d}:{n//60%60:02d}:{n%60:02d}'
        if phase=='discovering':
            self.count.set('0'); self.progress_text.set(f'Discovered: {done:,}\nElapsed: {duration(elapsed)}'); self.status.set(self.tr('Discovering eligible files…','যোগ্য ফাইল খোঁজা হচ্ছে…'))
        elif total is not None:
            if str(self.progress.cget('mode'))!='determinate':self.progress.stop();self.progress.configure(mode='determinate')
            self.progress.configure(maximum=max(total,1),value=done)
            self.count.set(f'{done:,} / {total:,}');pct=100*done/total if total else 0
            self.progress_text.set(f'{pct:.1f}%  |  Remaining: {max(0,total-done):,}  |  {d.get("speed",0):.1f}/s\nElapsed: {duration(elapsed)}  |  ETA: {duration(eta) if phase=="scanning" else "—"}')
            self.status.set(self.tr({'scanning':'Scanning…','paused':'Paused between items','reporting':'Writing final reports…','finished':'Scan processing finished','stopped':'Stopped · remaining files reported'}.get(phase,phase),{'scanning':'স্ক্যান চলছে…','paused':'বিরতি','reporting':'রিপোর্ট লেখা হচ্ছে…','finished':'স্ক্যান শেষ','stopped':'বন্ধ · বাকি ফাইল রিপোর্টে'}.get(phase,phase)))
        self.review.set(str(d['review']));self.detect.set(str(d['detection']));self.cover.set(str(d['incomplete'])); self.engine_text.set(f'AI evaluated items: {d["ai_evaluated"]:,} (supported formats only)');
        if d.get('path'):self.current_path.set(d['path'])
    def poll(self):
        try:
            for _ in range(250):
                kind,val=self.q.get_nowait()
                if kind=='line':
                    if val.startswith('SCAN_PROGRESS '):
                        try:self.update_progress(json.loads(val[len('SCAN_PROGRESS '):]));continue
                        except (ValueError,KeyError,TypeError):pass
                    self.write(val)
                    if val.startswith('Report folder:'):
                        self.report_dir=Path(val.split(':',1)[1].strip());self.report_path.set(str(self.report_dir))
                    if val.startswith(('Dashboard:','Report:')):
                        p=Path(val.split(':',1)[1].strip()); self.latest=p if p.is_file() else None
                elif kind=='report_data':
                    path,data=val
                    if self.report_dir and path.parent==self.report_dir:
                        if path.name=='report.json' and (self.report_dir/'combined_report.json').is_file() and not self.vt_running:continue
                        self.report_view.load(data,path);self.tabs.select(1)
                elif kind=='vt_progress':
                    self.status.set('Local scan finished · reputation: {} requests / {} rows'.format(*val))
                elif kind=='vt_done':
                    path,data,error=val;self.vt_running=False;self.vt_config=None;self.start.configure(state='normal');self.stop.configure(state='disabled');self.progress.stop()
                    if error:self.write('VirusTotal unavailable: '+error);self.status.set('Local scan complete · external lookup unavailable');self.load_native_report()
                    else:self.report_view.load(data,path);self.tabs.select(1);self.status.set('Local scan and reputation report ready');self.write('Combined report: '+str(path));self.api_settings.status.set('Combined report saved')
                elif kind=='report_error':
                    path,error=val
                    if self.report_dir and path.parent==self.report_dir:self.report_view.reset('Report unavailable: '+error);self.write('Report unavailable: '+error)
                elif kind=='done':
                    self.busy=False; self.proc=None; self.progress.stop(); self.start.configure(state='normal'); self.stop.configure(state='disabled'); self.pause_btn.configure(state='disabled');
                    if self.control:
                        try:self.control.unlink(missing_ok=True)
                        except OSError:pass
                        self.control=None
                    self.status.set(self.tr('Stopped · see pending / coverage report','বন্ধ · বাকি ফাইল দেখুন') if val==130 or self.cancelled else self.tr('Completed · review coverage','সম্পন্ন · কভারেজ যাচাই করুন') if val==0 else self.tr(f'Finished with code {val} · see log',f'কোড {val} · লগ দেখুন')); self.summarize(); self.load_native_report()
                    if val==0 and not self.cancelled and self.vt_config and self.report_dir:self.start_vt(self.vt_config)
                    self.vt_config=None
        except queue.Empty:pass
        self.win.after(100,self.poll)
    def summarize(self):
        if not self.latest:return
        try:
            d=json.loads(self.latest.with_name('scan_summary.json').read_text(encoding='utf-8'));c=d.get('coverage',{})
            if d.get('mode')=='demo':self.status.set(self.tr('DEMO ONLY · harmless fixtures','শুধু ক্ষতিহীন ডেমো'))
            if c.get('pending_files') or c.get('skipped_paths') or c.get('walk_errors') or not c.get('discovery_complete',True):
                self.write(f'Coverage: {c.get("pending_files",0)} pending, {c.get("skipped_paths",0)} skipped paths, {c.get("walk_errors",0)} discovery errors. Excluded subtrees may contain unknown numbers of files.')
            self.write(f'Final report: {self.latest}');self.write('See Incomplete / Skipped for file paths and reasons.')
        except Exception as e:self.write('Summary unavailable: '+str(e))
    def pause_scan(self):
        if not self.busy or not self.control or self.cancelled:return
        self.paused=not self.paused;self.control.write_text('pause' if self.paused else 'run',encoding='utf8');self.pause_btn.configure(text=self.tr('Resume','চালু করুন') if self.paused else self.tr('Pause','বিরতি'));self.status.set(self.tr('Pause requested · after current item','বিরতির অনুরোধ · বর্তমান ফাইলের পরে') if self.paused else self.tr('Resuming…','আবার চলছে…'))
    def cancel(self):
        if self.vt_running:self.vt_cancel.set();self.status.set('Stopping external lookups after current request');return
        self.cancelled=True;self.pause_btn.configure(state='disabled')
        if self.control:self.control.write_text('stop',encoding='utf8')
        if self.active_mode=='AI compatibility' and self.proc and self.proc.poll() is None:self.proc.terminate()
        self.status.set(self.tr('Stop requested · finishing current item and reports','বন্ধের অনুরোধ · বর্তমান ফাইল ও রিপোর্ট শেষ হচ্ছে'))
    def open_web_view(self):
        # The browser is optional. Native scan and report remain available.
        if getattr(sys,'frozen',False):
            messagebox.showinfo('Web view','Use RUN_WEB from the source package for the optional browser interface. The installed desktop scanner works independently.');return
        if self.web_dialog and self.web_dialog.winfo_exists():
            self.web_dialog.lift();return
        if not self.web_session:
            if self.busy or self.vt_running:
                messagebox.showinfo('Web view','Finish the current desktop scan before starting a web session.');return
            root=Path(self.root.get()).expanduser().resolve()
            source=root/'Web_Scan_Input';out=root/'Web_Scan_Reports'
            try:
                from local_web_session import LocalWebSession
                source.mkdir(parents=True,exist_ok=True)
                trusted=root if self.trust.get() and not PUBLIC else None
                self.web_session=LocalWebSession(source,out,trusted)
            except Exception as e:
                messagebox.showerror('Web view','Could not start local web service: '+str(e));return
        session=self.web_session
        w=tk.Toplevel(self.win);self.web_dialog=w;w.title('Optional local web view');w.transient(self.win)
        frame=ttk.Frame(w,padding=16);frame.pack(fill='both',expand=True)
        ttk.Label(frame,text='Local web dashboard',style='Section.TLabel').pack(anchor='w')
        ttk.Label(frame,text='Desktop stays available. The browser uses a separate local scan session. Do not share the session token.',wraplength=480).pack(anchor='w',pady=8)
        ttk.Label(frame,text='Local address').pack(anchor='w')
        ttk.Entry(frame,textvariable=tk.StringVar(master=w,value=session.url),state='readonly',width=55).pack(fill='x')
        ttk.Label(frame,text='Session token (paste into browser to connect)').pack(anchor='w',pady=(8,0))
        ttk.Entry(frame,textvariable=tk.StringVar(master=w,value=session.token),state='readonly',width=55).pack(fill='x')
        def copy_token():
            self.win.clipboard_clear();self.win.clipboard_append(session.token)
        bar=ttk.Frame(frame);bar.pack(fill='x',pady=8)
        ttk.Button(bar,text='Copy token',command=copy_token).pack(side='left')
        ttk.Button(bar,text='Open browser',command=lambda:webbrowser.open(session.url)).pack(side='left',padx=6)
        ttk.Button(bar,text='Stop web view',command=self.stop_web_view).pack(side='left')
        ttk.Button(frame,text='Open web input folder',command=lambda:self.open_path(session.state.source)).pack(anchor='w')
        ttk.Label(frame,text='Drag a file into the browser or use its input folder. Browser API settings are separate and session-only.',wraplength=480).pack(anchor='w',pady=(8,0))
        w.protocol('WM_DELETE_WINDOW',w.destroy)
        webbrowser.open(session.url)
    def stop_web_view(self,quiet=False):
        if not self.web_session:return True
        if not self.web_session.stop():
            if not quiet:messagebox.showinfo('Web view','A web scan is running. Stop web view after its report is ready.')
            return False
        self.web_session=None
        if self.web_dialog and self.web_dialog.winfo_exists():self.web_dialog.destroy()
        self.web_dialog=None
        return True
    def open_path(self,p):
        if os.name=='nt':os.startfile(p)
        else:subprocess.Popen(['open' if sys.platform=='darwin' else 'xdg-open',str(p)])
    def open_report_folder(self):
        if self.report_dir and self.report_dir.is_dir():self.open_path(self.report_dir)
        else:messagebox.showinfo('Report','No report folder for this run yet.')
    def open_issues(self):
        p=self.report_dir/'incomplete_skipped_pending.csv' if self.report_dir else None
        if not p or not p.is_file():messagebox.showinfo('Coverage','Detailed coverage list is generated at scan end or graceful stop. The live journal is in the report folder.');return
        w=tk.Toplevel(self.win);w.title('Incomplete / Skipped / Pending');w.geometry('1000x500');frame=ttk.Frame(w,padding=10);frame.pack(fill='both',expand=True)
        ttk.Label(frame,text='All paths and reasons: browse pages or open full CSV. Excluded folder contents are not counted.').pack(anchor='w')
        top=ttk.Frame(frame);top.pack(fill='x');info=tk.StringVar();ttk.Label(top,textvariable=info).pack(side='left');ttk.Button(top,text='Open full CSV',command=lambda:self.open_path(p)).pack(side='right')
        view=ttk.Treeview(frame,columns=('path','status','reason'),show='headings');sb=ttk.Scrollbar(frame,orient='vertical',command=view.yview);view.configure(yscrollcommand=sb.set);sb.pack(side='right',fill='y');view.pack(fill='both',expand=True)
        for col,title,width in [('path','File / package',400),('status','Status',130),('reason','Reason',430)]:view.heading(col,text=title);view.column(col,width=width)
        f=p.open(encoding='utf-8-sig',newline='');reader=csv.reader(f);next(reader,None);page=[0];cache=[]
        def show(i):
            while len(cache)<=i:
                import itertools
                rows=list(itertools.islice(reader,200))
                if not rows:break
                cache.append(rows)
            if i<0 or i>=len(cache):
                if not cache:info.set('No recorded coverage issues')
                return
            page[0]=i;view.delete(*view.get_children());
            for row in cache[i]:view.insert('', 'end', values=row)
            info.set(f'Page {i+1} · {len(cache[i])} rows')
        ttk.Button(top,text='Previous',command=lambda:show(page[0]-1)).pack(side='right');ttk.Button(top,text='Next',command=lambda:show(page[0]+1)).pack(side='right');show(0)
        def close():f.close();w.destroy()
        w.protocol('WM_DELETE_WINDOW',close)
    def vt_latest(self):
        if self.busy or self.vt_running:return
        if not self.report_dir or not (self.report_dir/'report.json').is_file():messagebox.showinfo('VirusTotal','Complete a local scan first.');return
        try:config=self.api_settings.config(custom=self.active_mode=='Custom file / folder',force=True)
        except Exception as e:self.api_settings.status.set(str(e));return
        self.start_vt(config)
    def start_vt(self,config):
        if self.vt_running or not self.report_dir:return
        path=self.report_dir/'report.json'
        if not path.is_file():return
        self.vt_running=True;self.vt_cancel.clear();self.start.configure(state='disabled');self.stop.configure(state='normal');self.status.set('Local scan finished · checking external reputation');self.progress.configure(mode='indeterminate');self.progress.start(80)
        def work():
            try:
                from combined_reputation import combine,write_combined
                data=json.loads(path.read_text(encoding='utf8'))
                result=combine(data,*config,cancel=self.vt_cancel,progress=lambda a,b:self.q.put(('vt_progress',(a,b))))
                out=write_combined(path,result);self.q.put(('vt_done',(out,result,None)))
            except Exception as e:self.q.put(('vt_done',(path,None,type(e).__name__)))
        threading.Thread(target=work,daemon=True).start()
    def load_native_report(self):
        if not self.report_dir:return
        path=self.report_dir/'combined_report.json'
        if not path.is_file():path=self.report_dir/'report.json'
        if not path.is_file():return
        def reader():
            try:self.q.put(('report_data',(path,json.loads(path.read_text(encoding='utf-8')))))
            except Exception as e:self.q.put(('report_error',(path,str(e))))
        threading.Thread(target=reader,daemon=True).start()
    def open_latest(self):
        self.tabs.select(1)
        if self.report_view.path.get()=='—' and self.report_dir and not self.busy:self.load_native_report()
    def history(self):
        base=Path(self.root.get())/'Scan_Reports'; base.mkdir(parents=True,exist_ok=True);self.open_path(base)
    def close(self):
        if self.vt_running:
            self.vt_cancel.set();messagebox.showinfo('VirusTotal','Stopping external requests. Close after report is saved.');return
        if self.busy:
            if not messagebox.askyesno(self.tr('Scan running','স্ক্যান চলছে'),self.tr('Stop current scan and exit? Partial results may be incomplete.','স্ক্যান বন্ধ করে বের হবেন? ফলাফল অসম্পূর্ণ হতে পারে।')):return
            self.cancel();return
        if not self.stop_web_view():return
        self.win.destroy()

if __name__=='__main__':
    root=make_root(); App(root); root.mainloop()
