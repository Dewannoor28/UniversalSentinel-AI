"""Native, paged report viewer for the desktop application."""
import tkinter as tk
from tkinter import ttk
from pathlib import Path
from report_advice import assess, entries, target

class ReportView(ttk.Frame):
    PAGE=100
    def __init__(self,parent):
        super().__init__(parent,padding=8)
        self.rows=[];self.filtered=[];self.page=0;self.demo=False;self.info=tk.StringVar(value='Run a scan to view its report.')
        self.filter=tk.StringVar(value='Priority / review');self.search=tk.StringVar();self.path=tk.StringVar(value='—');self.selected_path=tk.StringVar(value='—');self.countinfo=tk.StringVar(value='');self.details_title=tk.StringVar(value='Selected file evidence and recommendation')
        self.columnconfigure(0,weight=1);self.rowconfigure(3,weight=3,minsize=100);self.rowconfigure(5,weight=2,minsize=90)
        summary=ttk.Frame(self);summary.grid(row=0,column=0,sticky='ew');summary.columnconfigure(0,weight=1)
        ttk.Label(summary,textvariable=self.info,anchor='w',style='Section.TLabel').grid(row=0,column=0,sticky='ew')
        ttk.Label(summary,textvariable=self.countinfo,anchor='w',style='Muted.TLabel').grid(row=1,column=0,sticky='ew')
        controls=ttk.Frame(self);controls.grid(row=1,column=0,sticky='ew',pady=4);controls.columnconfigure(1,weight=1)
        combo=ttk.Combobox(controls,textvariable=self.filter,state='readonly',width=19,values=('Priority / review','All results','Archive members','Incomplete','No indicators','Demo / test'));combo.grid(row=0,column=0)
        combo.bind('<<ComboboxSelected>>',lambda e:self.refresh())
        search=ttk.Entry(controls,textvariable=self.search,width=16);search.grid(row=0,column=1,sticky='ew',padx=5);search.bind('<Return>',lambda e:self.refresh())
        ttk.Button(controls,text='Search',command=self.refresh).grid(row=0,column=2)
        ttk.Button(controls,text='Clear',command=self.clear_search).grid(row=0,column=3,padx=(4,0))
        nav=ttk.Frame(self);nav.grid(row=2,column=0,sticky='ew',pady=(0,3));self.pageinfo=tk.StringVar(value='0 results')
        self.prev=ttk.Button(nav,text='Previous',command=lambda:self.show(self.page-1));self.prev.pack(side='left')
        self.next=ttk.Button(nav,text='Next',command=lambda:self.show(self.page+1));self.next.pack(side='left',padx=4)
        ttk.Label(nav,textvariable=self.pageinfo).pack(side='right')
        table=ttk.Frame(self);table.grid(row=3,column=0,sticky='nsew');table.columnconfigure(0,weight=1);table.rowconfigure(0,weight=1)
        self.tree=ttk.Treeview(table,columns=('priority','target','action'),show='headings',height=7,selectmode='browse')
        for col,label,width,stretch in [('priority','Priority',135,False),('target','File / application',430,True),('action','Recommended action',225,False)]:
            self.tree.heading(col,text=label);self.tree.column(col,width=width,minwidth=90,stretch=stretch)
        scroll=ttk.Scrollbar(table,orient='vertical',command=self.tree.yview);horizontal=ttk.Scrollbar(table,orient='horizontal',command=self.tree.xview)
        self.tree.configure(yscrollcommand=scroll.set,xscrollcommand=horizontal.set)
        self.tree.grid(row=0,column=0,sticky='nsew');scroll.grid(row=0,column=1,sticky='ns');horizontal.grid(row=1,column=0,sticky='ew')
        self.tree.bind('<<TreeviewSelect>>',self.detail);self.tree.bind('<Double-1>',self.expand_detail)
        selection=ttk.Frame(self);selection.grid(row=4,column=0,sticky='ew',pady=(5,2));selection.columnconfigure(1,weight=1)
        ttk.Label(selection,text='Selected file:').grid(row=0,column=0,sticky='w')
        ttk.Entry(selection,textvariable=self.selected_path,state='readonly').grid(row=0,column=1,sticky='ew',padx=5)
        ttk.Button(selection,text='Full evidence',command=self.expand_detail).grid(row=0,column=2)
        detail=ttk.Frame(self);detail.grid(row=5,column=0,sticky='nsew');detail.columnconfigure(0,weight=1);detail.rowconfigure(1,weight=1)
        ttk.Label(detail,textvariable=self.details_title,style='Section.TLabel').grid(row=0,column=0,sticky='w')
        self.text=tk.Text(detail,wrap='word',height=5,width=35,state='disabled',padx=8,pady=5);self.text.grid(row=1,column=0,sticky='nsew')
        sb=ttk.Scrollbar(detail,command=self.text.yview);sb.grid(row=1,column=1,sticky='ns');self.text.configure(yscrollcommand=sb.set)
        saved=ttk.Frame(self);saved.grid(row=6,column=0,sticky='ew',pady=(4,0));saved.columnconfigure(1,weight=1)
        ttk.Label(saved,text='Saved report:').grid(row=0,column=0,sticky='w')
        ttk.Entry(saved,textvariable=self.path,state='readonly').grid(row=0,column=1,sticky='ew',padx=5)
        ttk.Label(saved,text='Read-only advice · verify before removal',style='Muted.TLabel').grid(row=1,column=1,sticky='w')
    def clear_search(self):
        self.search.set('');self.refresh()
    def expand_detail(self,event=None):
        if not self.tree.selection():return
        self.detail()
        w=tk.Toplevel(self);w.title('File evidence and recommendation')
        w.geometry(f'{min(920,w.winfo_screenwidth()-80)}x{min(650,w.winfo_screenheight()-100)}')
        w.transient(self.winfo_toplevel());frame=ttk.Frame(w,padding=12);frame.pack(fill='both',expand=True)
        ttk.Entry(frame,textvariable=tk.StringVar(master=w,value=self.selected_path.get()),state='readonly').pack(fill='x',pady=(0,8))
        area=ttk.Frame(frame);area.pack(fill='both',expand=True);area.columnconfigure(0,weight=1);area.rowconfigure(0,weight=1)
        text=tk.Text(area,wrap='word',padx=12,pady=10,bg=self.text.cget('bg'),fg=self.text.cget('fg'),font=self.text.cget('font'))
        text.grid(row=0,column=0,sticky='nsew');sb=ttk.Scrollbar(area,command=text.yview);sb.grid(row=0,column=1,sticky='ns');text.configure(yscrollcommand=sb.set)
        content=self.text.get('1.0','end-1c');text.insert('1.0',content);text.configure(state='disabled')
        def copy():
            w.clipboard_clear();w.clipboard_append(content)
        ttk.Button(frame,text='Copy evidence',command=copy).pack(side='left',pady=(8,0))
        ttk.Button(frame,text='Close',command=w.destroy).pack(side='right',pady=(8,0))
    def write(self,s):
        self.text.configure(state='normal');self.text.delete('1.0','end');self.text.insert('1.0',s);self.text.configure(state='disabled')
    def reset(self,message='Scanning… report will appear here.'):
        self.rows=[];self.filtered=[];self.page=0;self.path.set('—');self.selected_path.set('—');self.info.set(message);self.countinfo.set('');self.show(0);self.write(message)
    def load(self,data,report_path):
        self.demo=data.get('mode')=='demo';self.rows=list(entries(data));self.path.set(str(report_path))
        c=data.get('coverage',{});self.info.set('Input scan: {} processed | {} review | {} signature matches | {} pending'.format(c.get('processed_files',sum(not r.get('archive_member') for r in self.rows)),c.get('review',0),c.get('detection',0),c.get('pending_files',0)))
        self.countinfo.set('Report rows: {} total ({} archive members) · {} input coverage warnings'.format(len(self.rows),sum(bool(r.get('archive_member')) for r in self.rows),c.get('incomplete',0)))
        if data.get('reputation_summary'):
            v=data['reputation_summary'];self.countinfo.set(self.countinfo.get()+' · VT new requests: '+str(v.get('new_requests',0)))
        self.filter.set('All results');self.search.set('');self.refresh()
        if not self.rows:
            inventory=data.get('inventory',{})
            self.write('\n\n'.join(k+'\n'+str(v) for k,v in inventory.items()) if inventory else 'No completed file records. See coverage and scan log.')
    def advice(self,r):
        return r.get('recommendation') or assess(r,self.demo)
    def refresh(self):
        mode=self.filter.get();q=self.search.get().strip().casefold();self.filtered=[]
        for i,r in enumerate(self.rows):
            a=self.advice(r);p=a['priority']
            if mode=='Priority / review' and p not in ('High priority','Review','Incomplete'):continue
            if mode=='Archive members' and not r.get('archive_member'):continue
            if mode=='Incomplete' and not (p=='Incomplete' or a['warnings']):continue
            if mode=='No indicators' and p!='No indicators':continue
            if mode=='Demo / test' and p not in ('Demo','Test'):continue
            if q and q not in (target(r)+' '+p+' '+a['action']).casefold():continue
            self.filtered.append(i)
        self.show(0)
    def show(self,page):
        last=max(0,(len(self.filtered)-1)//self.PAGE);self.page=max(0,min(last,page));self.tree.delete(*self.tree.get_children())
        for i in self.filtered[self.page*self.PAGE:(self.page+1)*self.PAGE]:
            r=self.rows[i];a=self.advice(r);self.tree.insert('','end',iid=str(i),values=(a['priority'],target(r),a['action']))
        self.pageinfo.set('{} matching rows | Page {} of {}'.format(len(self.filtered),self.page+1,last+1));self.prev.configure(state='normal' if self.page>0 else 'disabled');self.next.configure(state='normal' if self.page<last else 'disabled')
        children=self.tree.get_children()
        if children:self.tree.selection_set(children[0]);self.detail()
        else:self.selected_path.set('—');self.write('No matching completed records. Select All results or review coverage.')
    def detail(self,event=None):
        selected=self.tree.selection()
        if not selected:return
        r=self.rows[int(selected[0])];a=self.advice(r);self.selected_path.set(target(r))
        parts=r.get('files',[r]);hashes=[str(p.get('sha256','')) for p in parts if p.get('sha256')]
        text=[target(r),'Status: '+str(r.get('status','')),'Priority: '+a['priority'],'Recommended action: '+a['action'],a['reason'],'','Evidence / why flagged:']
        text+=a['evidence'] or ['No matching evidence.']
        if hashes:text+=['','SHA-256:']+hashes
        if a['warnings']:text+=['','Coverage warnings:']+a['warnings']
        self.write('\n'.join(text))
