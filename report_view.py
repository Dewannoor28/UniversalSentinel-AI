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
        self.filter=tk.StringVar(value='Priority / review');self.search=tk.StringVar();self.path=tk.StringVar(value='—')
        self.columnconfigure(0,weight=1);self.rowconfigure(3,weight=3);self.rowconfigure(5,weight=2)
        ttk.Label(self,textvariable=self.info,width=55,anchor='w').grid(row=0,column=0,sticky='ew')
        controls=ttk.Frame(self);controls.grid(row=1,column=0,sticky='ew',pady=4);controls.columnconfigure(1,weight=1)
        combo=ttk.Combobox(controls,textvariable=self.filter,state='readonly',width=18,values=('Priority / review','All results','Archive members','Incomplete','No indicators','Demo / test'));combo.grid(row=0,column=0)
        combo.bind('<<ComboboxSelected>>',lambda e:self.refresh())
        search=ttk.Entry(controls,textvariable=self.search,width=16);search.grid(row=0,column=1,sticky='ew',padx=4);search.bind('<Return>',lambda e:self.refresh())
        ttk.Button(controls,text='Search',command=self.refresh).grid(row=0,column=2)
        nav=ttk.Frame(self);nav.grid(row=2,column=0,sticky='ew');self.pageinfo=tk.StringVar(value='0 results')
        ttk.Button(nav,text='Previous',command=lambda:self.show(self.page-1)).pack(side='left');ttk.Button(nav,text='Next',command=lambda:self.show(self.page+1)).pack(side='left');ttk.Label(nav,textvariable=self.pageinfo).pack(side='right')
        table=ttk.Frame(self);table.grid(row=3,column=0,sticky='nsew');table.columnconfigure(0,weight=1);table.rowconfigure(0,weight=1)
        self.tree=ttk.Treeview(table,columns=('priority','target','action'),show='headings',height=5)
        for col,label,width in [('priority','Priority',105),('target','File / app',200),('action','Recommended action',175)]:
            self.tree.heading(col,text=label);self.tree.column(col,width=width,minwidth=65,stretch=True)
        scroll=ttk.Scrollbar(table,orient='vertical',command=self.tree.yview);self.tree.configure(yscrollcommand=scroll.set);self.tree.grid(row=0,column=0,sticky='nsew');scroll.grid(row=0,column=1,sticky='ns')
        self.tree.bind('<<TreeviewSelect>>',self.detail)
        ttk.Entry(self,textvariable=self.path,state='readonly').grid(row=4,column=0,sticky='ew',pady=3)
        detail=ttk.Frame(self);detail.grid(row=5,column=0,sticky='nsew');detail.columnconfigure(0,weight=1);detail.rowconfigure(0,weight=1)
        self.text=tk.Text(detail,wrap='word',height=6,width=35,state='disabled');self.text.grid(row=0,column=0,sticky='nsew');sb=ttk.Scrollbar(detail,command=self.text.yview);sb.grid(row=0,column=1,sticky='ns');self.text.configure(yscrollcommand=sb.set)
        ttk.Label(self,text='Read-only advice · review evidence before removal',width=55,anchor='w').grid(row=6,column=0,sticky='ew')
    def write(self,s):
        self.text.configure(state='normal');self.text.delete('1.0','end');self.text.insert('1.0',s);self.text.configure(state='disabled')
    def reset(self,message='Scanning… report will appear here.'):
        self.rows=[];self.filtered=[];self.page=0;self.path.set('—');self.info.set(message);self.show(0);self.write(message)
    def load(self,data,report_path):
        self.demo=data.get('mode')=='demo';self.rows=list(entries(data));self.path.set(str(report_path))
        c=data.get('coverage',{});self.info.set('Scanned: {} | Review: {} | Matches: {} | Pending: {}'.format(c.get('processed_files',len(self.rows)),c.get('review',0),c.get('detection',0),c.get('pending_files',0)))
        self.filter.set('All results' if self.demo else 'Priority / review');self.search.set('');self.refresh()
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
        self.pageinfo.set('{} results | {}/{}'.format(len(self.filtered),self.page+1,last+1))
        children=self.tree.get_children()
        if children:self.tree.selection_set(children[0]);self.detail()
        else:self.write('No matching completed records. Select All results or review coverage.')
    def detail(self,event=None):
        selected=self.tree.selection()
        if not selected:return
        r=self.rows[int(selected[0])];a=self.advice(r)
        parts=r.get('files',[r]);hashes=[str(p.get('sha256','')) for p in parts if p.get('sha256')]
        text=[target(r),'Status: '+str(r.get('status','')),'Priority: '+a['priority'],'Recommended action: '+a['action'],a['reason'],'','Evidence / why flagged:']
        text+=a['evidence'] or ['No matching evidence.']
        if hashes:text+=['','SHA-256:']+hashes
        if a['warnings']:text+=['','Coverage warnings:']+a['warnings']
        self.write('\n'.join(text))
