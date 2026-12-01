"""Local scan controls, append-only evidence journal, and coverage exports."""
import csv, json, os, time
from pathlib import Path

class Progress:
    def __init__(self,out):
        self.out=Path(out); self.start=time.monotonic(); self.paused=0; self.control=os.environ.get('SENTINEL_SCAN_CONTROL'); self.counts={'review':0,'detection':0,'incomplete':0,'ai_evaluated':0}; self.last=0
        self.journal=self.out/'scan_journal.jsonl'
        self.journal.touch()
        print('Report folder:',self.out,flush=True)
    def event(self,phase,done=0,total=None,path='',force=False):
        now=time.monotonic()
        if not force and now-self.last<0.25:return
        self.last=now; elapsed=now-self.start; active=max(.001,elapsed-self.paused)
        speed=done/active; eta=(total-done)/speed if total is not None and speed>0 else None
        obj=dict(phase=phase,done=done,total=total,path=str(path),elapsed=round(elapsed,2),speed=round(speed,2),eta=round(eta,2) if eta is not None else None,**self.counts)
        print('SCAN_PROGRESS '+json.dumps(obj,ensure_ascii=True),flush=True)
    def gate(self,done=0,total=None):
        if not self.control:return True
        p=Path(self.control); start=time.monotonic()
        while True:
            try: state=p.read_text(encoding='utf8').strip()
            except OSError:state='run'
            if state=='stop':self.paused+=time.monotonic()-start;return False
            if state!='pause':self.paused+=time.monotonic()-start;return True
            self.event('paused',done,total,force=True);time.sleep(.4)
    def record(self,r):
        with self.journal.open('a',encoding='utf8') as f:f.write(json.dumps(r,ensure_ascii=True)+'\n')
        s=r.get('status','').lower();self.counts['review']+=int('review' in s);self.counts['detection']+=int(s=='detection');self.counts['incomplete']+=int(bool(r.get('warnings') or r.get('partial') or r.get('errors') or s=='incomplete'))
        files=r.get('files',[r])+r.get('archive_members',[]);self.counts['ai_evaluated']+=sum(x.get('engines',{}).get('EMBER_AI',{}).get('status')=='evaluated' for x in files)

def safe(value):
    value=str(value)
    return "'"+value if value.lstrip().startswith(('=','+','-','@')) else value

def coverage_rows(data):
    for r in data.get('files',[]):
        if r.get('warnings') or r.get('status')=='Incomplete':
            for w in r.get('warnings') or ['Incomplete: see full report']:
                yield (r['path'],r['status'],w)
        for m in r.get('archive_members',[]):
            for w in m.get('warnings',[]):yield (m['path'],m['status'],w)
    for p in data.get('packages',[]):
        for err in p.get('errors',[]):yield (p.get('package',''),'Incomplete',err)
        for r in p.get('files',[]):
            for w in r.get('warnings',[]):yield (r.get('device_path',r.get('file',r.get('path',p.get('package','')))),p.get('status','Incomplete'),w)
        if p.get('partial') and not p.get('errors') and not any(r.get('warnings') for r in p.get('files',[])):
            yield (p.get('package',''),'Incomplete','No accessible APK or incomplete analysis')
    for r in data.get('coverage',{}).get('issues',[]):yield (r['path'],r['status'],r['reason'])
    for p in data.get('pending',[]):yield (p,'Pending','Not scanned: stopped or configured scan limit')

def export_coverage(out,data):
    with (Path(out)/'incomplete_skipped_pending.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['path_or_package','status','reason'])
        for row in coverage_rows(data):w.writerow([safe(v) for v in row])
    (Path(out)/'scan_summary.json').write_text(json.dumps({k:v for k,v in data.items() if k not in ('files','packages','inventory','pending')},ensure_ascii=True,indent=2),encoding='utf8')
