"""Single-user local web interface; scans only the operator-selected root."""
import argparse, hmac, json, os, secrets, subprocess, sys, threading, tempfile, re, shutil
from urllib.parse import unquote
from combined_reputation import combine, write_combined, valid_key, test_connection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

ROOT=Path(__file__).resolve().parent

class State:
    def __init__(self,source,out,trusted_project=None,cache=None):
        self.source=Path(source).resolve();self.out=Path(out).resolve()
        if not self.source.exists():raise ValueError('Input path does not exist')
        self.out.mkdir(parents=True,exist_ok=True)
        if self.out==self.source or self.source in self.out.parents or self.out in self.source.parents:
            raise ValueError('Choose separate input and report directories, neither inside the other.')
        self.lock=threading.Lock();self.job={'status':'ready'};self.report=None;self.token=secrets.token_urlsafe(32);self.trusted_project=trusted_project;self.cache=cache;self.config=None;self.closed=False
    def set_config(self,data):
        if not isinstance(data,dict):raise ValueError('Invalid config')
        if data.get('enabled') is not True:
            with self.lock:self.config=None
            return
        key=data.get('key','');limit=data.get('limit',4)
        if not isinstance(key,str) or not valid_key(key) or type(limit)!=int or not 0<=limit<=500 or data.get('consent') is not True:raise ValueError('Valid key, consent and limit required')
        scope=data.get('scope','review')
        if scope not in ('review','all'):raise ValueError('Invalid scope')
        with self.lock:self.config=(key.strip(),limit,scope)
    def reserve(self):
        with self.lock:
            if self.closed or self.job['status']=='running':return False
            self.report=None;self.job={'status':'running'};return True
    def start(self,mode,staged=None,reserved=False):
        if mode not in ('demo','folder'):raise ValueError('Invalid mode')
        if not reserved and not self.reserve():return False
        with self.lock:config=self.config
        def worker():
            try:
                out=self.out/('web-'+secrets.token_hex(8));out.mkdir()
                cmd=[sys.executable,str(ROOT/'universal.py')]
                if self.trusted_project and mode!='demo':cmd=[sys.executable,str(ROOT/'scan_ai.py'),'--project',str(self.trusted_project),'--trusted-local-models','--xai','desktop']
                cmd+=[mode,'--out',str(out),'--max-files','1000']
                if mode=='folder':cmd+=['--path',str(staged[1] if staged else self.source),'--apk-manifest']
                env=os.environ.copy();env.pop('SENTINEL_MODEL_ROOT',None);env.pop('SENTINEL_SCAN_CONTROL',None)
                # A fixed command and authorized root; no shell, user supplied arguments or external lookups.
                proc=subprocess.run(cmd,cwd=ROOT,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=1800)
                reports=list(out.glob('scan_*/report.json'));report=reports[0] if len(reports)==1 else None
                vt_error=None
                if report and config and proc.returncode==0 and mode!='demo':
                    try:
                        key,limit,scope=config;data=json.loads(report.read_text(encoding='utf8'))
                        result=combine(data,key,limit,'all' if staged or self.source.is_file() else scope,cache=self.cache)
                        report=write_combined(report,result)
                    except Exception as e:vt_error=type(e).__name__
                with self.lock:
                    self.report=report;self.job={'status':'completed' if proc.returncode==0 and report else 'incomplete','code':proc.returncode,'reputation_error':vt_error}
            except Exception as e:
                with self.lock:self.job={'status':'error','error':type(e).__name__}
            finally:
                if staged:staged[0].cleanup()
        threading.Thread(target=worker,daemon=True).start()
        return True
    def snapshot(self):
        with self.lock:result=dict(self.job);report=self.report;result['api_enabled']=bool(self.config)
        result['trusted_ai']=bool(self.trusted_project)
        result['source']=str(self.source);result['output']=str(self.out)
        if report and report.is_file():
            from report_advice import entries,target,assess
            data=json.loads(report.read_text(encoding='utf-8'))
            rows=list(entries(data));result['count']=len(rows)
            result['coverage']=data.get('coverage',{});result['reputation_summary']=data.get('reputation_summary',{})
            result['rows']=[{'path':target(r),'status':r.get('status'),'advice':r.get('recommendation') or assess(r,data.get('mode')=='demo')} for r in rows[:200]]
            result['report']=str(report)
        return result

def handler(state,port):
    hosts={'localhost:'+str(port),'127.0.0.1:'+str(port)}
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def send(self,code,body,kind='application/json'):
            if isinstance(body,str):body=body.encode()
            self.send_response(code);self.send_header('Content-Type',kind);self.send_header('Content-Length',str(len(body)))
            self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('X-Frame-Options','DENY');self.send_header('Referrer-Policy','no-referrer')
            self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
            self.end_headers();self.wfile.write(body)
        def json(self,code,data):self.send(code,json.dumps(data,ensure_ascii=True))
        def allowed(self):return self.headers.get('Host','') in hosts
        def auth(self):
            return self.allowed() and hmac.compare_digest(self.headers.get('X-Local-Token',''),state.token)
        def do_GET(self):
            if not self.allowed():return self.json(403,{'error':'Use localhost or 127.0.0.1'})
            path=urlsplit(self.path).path
            assets={'/':('index.html','text/html; charset=utf-8'),'/app.js':('app.js','text/javascript; charset=utf-8'),'/style.css':('style.css','text/css; charset=utf-8')}
            if path in assets:
                name,kind=assets[path];return self.send(200,(ROOT/'web'/name).read_bytes(),kind)
            if path=='/api/status' and self.auth():
                try:return self.json(200,state.snapshot())
                except Exception:return self.json(500,{'error':'Report could not be read'})
            if path=='/api/report' and self.auth():
                with state.lock:report=state.report
                if report and report.is_file():
                    if report.stat().st_size>64*1024*1024:return self.json(413,{'error':'Use saved report path for large reports'})
                    return self.send(200,report.read_bytes())
            self.json(404,{'error':'Not available'})
        def do_POST(self):
            if not self.auth() or self.headers.get('Origin') not in {'http://'+h for h in hosts}:return self.json(403,{'error':'Authorization required'})
            if self.path=='/api/drop':return self.drop_file()
            if self.path not in ('/api/scan','/api/settings','/api/test-key'):return self.json(404,{'error':'Not found'})
            try:
                n=int(self.headers.get('Content-Length','0'))
                if not 0<n<=1024:raise ValueError('Invalid length')
                data=json.loads(self.rfile.read(n))
                if self.path=='/api/settings':state.set_config(data);return self.json(200,{'configured':bool(state.config)})
                if self.path=='/api/test-key':
                    key=data.get('key','')
                    if not isinstance(key,str) or not valid_key(key) or data.get('consent') is not True:raise ValueError('Key and consent required')
                    try:return self.json(200,{'status':test_connection(key,cache=state.cache)['status']})
                    except Exception:return self.json(503,{'error':'Connection test unavailable'})
                ok=state.start(data.get('mode'));self.json(202 if ok else 409,{'started':ok})
            except (ValueError,TypeError,AttributeError):self.json(400,{'error':'Invalid request'})
        def drop_file(self):
            # Loopback only, one staged file, no untrusted directory paths and no execution.
            try:n=int(self.headers.get('Content-Length','0'))
            except ValueError:return self.json(400,{'error':'Invalid size'})
            if not 0<n<=100*1024*1024:return self.json(413,{'error':'File must be 1 byte to 100 MiB'})
            if not state.reserve():return self.json(409,{'error':'Scan already running'})
            temp=None
            try:
                name=unquote(self.headers.get('X-File-Name','file.bin')).replace('\\','/').split('/')[-1]
                name='000_'+re.sub(r'[^A-Za-z0-9._-]','_',name)[:150].rstrip('. ') or 'file.bin'
                temp=tempfile.TemporaryDirectory(prefix='sentinel-drop-');p=Path(temp.name)/name
                self.connection.settimeout(30)
                with p.open('xb') as f:
                    remaining=n
                    while remaining:
                        chunk=self.rfile.read(min(1024*1024,remaining))
                        if not chunk:raise ValueError('Truncated input')
                        f.write(chunk);remaining-=len(chunk)
                state.start('folder',staged=(temp,p),reserved=True)
                temp=None;self.json(202,{'started':True})
            except Exception:
                if temp:temp.cleanup()
                with state.lock:state.job={'status':'error','error':'Local staging failed'}
                self.json(400,{'error':'Local staging failed'})
    return Handler

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',required=True,type=Path);p.add_argument('--out',type=Path,default=Path.home()/'UniversalSentinel_Web_Reports')
    p.add_argument('--port',type=int,default=8000);p.add_argument('--container',action='store_true',help='Only for a container with localhost-only published port')
    p.add_argument('--trusted-project',type=Path,help='Explicitly trust your own compatible model files; never use untrusted joblib')
    a=p.parse_args();state=State(a.input,a.out,a.trusted_project,cache=(a.out/'reputation_cache.sqlite3' if a.container else None))
    with ThreadingHTTPServer(('0.0.0.0' if a.container else '127.0.0.1',a.port),handler(state,a.port)) as server:
        print(f'Open http://127.0.0.1:{a.port}',flush=True)
        print('Local session token (enter in browser; do not share): '+state.token,flush=True)
        print('Authorized input:',state.source,flush=True)
        try:server.serve_forever()
        except KeyboardInterrupt:pass
if __name__=='__main__':main()
