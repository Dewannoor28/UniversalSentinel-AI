"""Opt-in, hash-only reputation research; never uploads files or rotates keys."""
import collections, datetime, json, os, re, sqlite3, time, urllib.request, urllib.error
from pathlib import Path

def round_robin(groups):
    q=collections.deque(iter(g) for g in groups)
    while q:
        g=q.popleft()
        try: item=next(g)
        except StopIteration: continue
        yield item
        q.append(g)

class Reputation:
    def __init__(self,db,key,limit=4):
        self.key=key.strip(); self.limit=min(500,max(0,limit));self.used=0
        if not self.key: raise ValueError('Set VT_API_KEY locally first.')
        self.db=sqlite3.connect(db,timeout=10)
        self.db.execute('CREATE TABLE IF NOT EXISTS cache (sha TEXT PRIMARY KEY, at REAL, result TEXT)')
        self.db.execute('CREATE TABLE IF NOT EXISTS requests (at REAL)')
        self.db.execute('CREATE TABLE IF NOT EXISTS hold (until REAL)')
        self.db.commit()
    def close(self):self.db.close()
    def lookup(self,sha,use_cache=True):
        if not re.fullmatch('[0-9a-f]{64}',sha):return {'status':'invalid hash'}
        now=time.time()
        self.db.execute('BEGIN IMMEDIATE')
        try:
            row=self.db.execute('SELECT at,result FROM cache WHERE sha=?',(sha,)).fetchone()
            if use_cache and row and now-row[0]<86400:
                return dict(json.loads(row[1]),cached=True)
            if self.used>=self.limit:return {'status':'local session budget reached'}
            if self.db.execute('SELECT 1 FROM hold WHERE until>?',(now,)).fetchone():return {'status':'provider paused'}
            self.db.execute('DELETE FROM requests WHERE at<?',(now-86400,))
            self.db.execute('DELETE FROM hold WHERE until<=?',(now,))
            self.db.execute('DELETE FROM cache WHERE at<?',(now-7*86400,))
            if self.db.execute('SELECT COUNT(*) FROM requests').fetchone()[0]>=500:return {'status':'local daily budget reached'}
            if self.db.execute('SELECT COUNT(*) FROM requests WHERE at>?',(now-60,)).fetchone()[0]>=4:return {'status':'local minute budget reached'}
            last=self.db.execute('SELECT MAX(at) FROM requests').fetchone()[0]
            if last is not None and now-last<16:return {'status':'local rate wait','retry_after':round(16-(now-last),1)}
            self.db.execute('INSERT INTO requests VALUES (?)',(now,));self.used+=1
        finally:self.db.commit()
        try:
            req=urllib.request.Request('https://www.virustotal.com/api/v3/files/'+sha,headers={'x-apikey':self.key})
            with urllib.request.urlopen(req,timeout=20) as r:
                obj=json.load(r)['data']['attributes']
            result={'status':'found','stats':obj.get('last_analysis_stats',{}),'last_analysis_date':obj.get('last_analysis_date')}
        except urllib.error.HTTPError as e:
            result={'status':'unknown hash' if e.code==404 else 'HTTP '+str(e.code)}
            if e.code in (401,403,429):
                self.db.execute('INSERT INTO hold VALUES (?)',(time.time()+(86400 if e.code==429 else 3600),));self.db.commit()
        except Exception as e:result={'status':'lookup failed','error':type(e).__name__}
        if result['status'] in ('found','unknown hash'):
            self.db.execute('INSERT OR REPLACE INTO cache VALUES (?,?,?)',(sha,time.time(),json.dumps(result)));self.db.commit()
        return result

def enrich(paths,db,key,limit=4):
    from report_advice import entries, target
    jobs=[]
    for p in paths:
        data=json.loads(Path(p).read_text(encoding='utf-8'))
        if data.get('mode')=='demo': raise ValueError('Synthetic demo reports must not be sent to VirusTotal.')
        rows=[]
        for r in entries(data):
            if r.get('recommendation',{}).get('priority') not in ('High priority','Review'):continue
            for item in r.get('files',[r]):
                sha=item.get('sha256','').lower()
                if re.fullmatch('[0-9a-f]{64}',sha):rows.append((str(p),target(r),sha))
        jobs.append(rows)
    client=Reputation(db,key,limit)
    try:
        results={str(p):[] for p in paths}; seen={}
        for p,label,sha in round_robin(jobs):
            if sha not in seen:
                result=client.lookup(sha)
                # Wait at most once for the locally enforced spacing, never bypass provider limits.
                if result['status']=='local rate wait':
                    time.sleep(result['retry_after']+.2);result=client.lookup(sha)
                seen[sha]=result
            r=seen[sha]
            stats=r.get('stats',{})
            advice=('Independent review required' if stats.get('malicious',0) or stats.get('suspicious',0) else 'No external verdict; retain local assessment' if r['status']!='found' else 'No malicious/suspicious votes reported; not proof of safety')
            results[p].append(dict(path=label,sha256=sha,reputation=r,advice=advice))
        for p,rows in results.items():
            out=Path(p).with_name('reputation_report.json')
            out.write_text(json.dumps({'source_report':p,'scope':'Supplementary hash reputation; local report unchanged','results':rows},indent=2,ensure_ascii=True),encoding='utf8')
            print('Reputation report:',out)
    finally:client.close()
