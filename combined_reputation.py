"""Supplementary reputation enrichment; preserves original local scan evidence."""
import hashlib, json, re, time, copy, collections, os, tempfile
from pathlib import Path
from reputation import Reputation, round_robin
from report_advice import entries, assess, export

CACHE=Path.home()/'.universalsentinel-reputation'/'cache.sqlite3'
def client(key,limit,cache=None):
    cache=Path(cache or CACHE);cache.parent.mkdir(parents=True,exist_ok=True)
    return Reputation(cache,key,limit)
def test_connection(key,cache=None):
    r=client(key,1,cache)
    try:
        # Fixed empty-file SHA-256, not the user's file.
        return r.lookup(hashlib.sha256(b'').hexdigest(), use_cache=False)
    finally:r.close()
def valid_key(key):
    return bool(re.fullmatch(r'[0-9a-fA-F]{64}',key.strip()))
def combine(data,key,limit=4,scope='review',cache=None,cancel=None,progress=None):
    data=copy.deepcopy(data)
    if data.get('mode') in ('demo','inventory'):raise ValueError('No external lookup for demo or inventory.')
    rows=list(entries(data))
    groups=[[],[],[]]
    for row in rows:
        rank=assess(row)['priority']
        # Explicit custom single-file scans use scope=all; keep root items ahead of ordinary archive members.
        chosen=scope=='all' or rank in ('High priority','Review')
        for part in row.get('files',[row]):
            sha=str(part.get('sha256','')).lower()
            if not chosen or not re.fullmatch('[0-9a-f]{64}',sha):continue
            groups[0 if rank in ('High priority','Review') and not row.get('archive_member') else 1 if not row.get('archive_member') else 2].append((part,sha))
    stats=collections.Counter();seen={};r=client(key,limit,cache)
    try:
        # Alternate eligible roots and archive members; deduplicate all requests by digest.
        for part,sha in round_robin(groups):
            if cancel and cancel.is_set():
                result={'status':'cancelled'}
            elif sha in seen:result=dict(seen[sha],duplicate=True)
            else:
                result=r.lookup(sha)
                if result['status']=='local rate wait':
                    delay=result['retry_after']+.2
                    if cancel and cancel.wait(delay):result={'status':'cancelled'}
                    else:
                        if not cancel:time.sleep(delay)
                        result=r.lookup(sha)
                seen[sha]=result
            part.setdefault('engines',{})['VirusTotal']=result
            stats[result['status']]+=1
            if progress:progress(r.used,sum(stats.values()))
        data['reputation_summary']={'scope':scope,'new_requests':r.used,'local_session_limit':limit,'status_counts':dict(stats),'note':'External reputation is separate from local status; unknown and unavailable are not benign. Local limits cannot account for other apps.'}
    finally:r.close()
    for row in rows:
        row['recommendation']=assess(row)
    return data
def write_combined(path,data):
    path=Path(path);folder=path.parent
    # Keep local report.json and recommendations.csv unchanged.
    import csv
    from report_advice import target
    from scan_progress import safe
    out=folder/'combined_report.json'
    with tempfile.NamedTemporaryFile(mode='w',encoding='utf8',dir=folder,delete=False) as f:
        tmp=Path(f.name);json.dump(data,f,ensure_ascii=True,indent=2)
    os.replace(tmp,out)
    with (folder/'combined_recommendations.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['path','local_status','combined_priority','action','evidence','warnings'])
        for row in entries(data):
            a=row['recommendation'];w.writerow([safe(x) for x in (target(row),row.get('status',''),a['priority'],a['action'],' | '.join(a['evidence']),' | '.join(a['warnings']))])
    return out
