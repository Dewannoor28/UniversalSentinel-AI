"""Single-user local web interface; scans only the operator-selected root."""
import argparse, hmac, json, os, secrets, subprocess, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

ROOT=Path(__file__).resolve().parent

class State:
    def __init__(self,source,out):
        self.source=Path(source).resolve();self.out=Path(out).resolve()
        if not self.source.exists():raise ValueError('Input path does not exist')
        self.out.mkdir(parents=True,exist_ok=True)
        if self.out==self.source or self.source in self.out.parents or self.out in self.source.parents:
            raise ValueError('Choose separate input and report directories, neither inside the other.')
        self.lock=threading.Lock();self.job={'status':'ready'};self.report=None;self.token=secrets.token_urlsafe(32)
    def start(self,mode):
        if mode not in ('demo','folder'):raise ValueError('Invalid mode')
        with self.lock:
            if self.job['status']=='running':return False
            self.report=None;self.job={'status':'running'}
        def worker():
            try:
                out=self.out/('web-'+secrets.token_hex(8));out.mkdir()
                cmd=[sys.executable,str(ROOT/'sentinel_cli.py'),'scan',mode,'--out',str(out),'--max-files','1000']
                if mode=='folder':cmd.append(str(self.source))
                # A fixed command and authorized root; no shell, user supplied arguments or external lookups.
                proc=subprocess.run(cmd,cwd=ROOT,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=1800)
                reports=list(out.glob('scan_*/report.json'))
                with self.lock:
                    self.report=reports[0] if len(reports)==1 else None
                    self.job={'status':'completed' if proc.returncode==0 and self.report else 'incomplete','code':proc.returncode}
            except Exception as e:
                with self.lock:self.job={'status':'error','error':type(e).__name__}
        threading.Thread(target=worker,daemon=True).start()
        return True
    def snapshot(self):
        with self.lock:result=dict(self.job);report=self.report
        result['source']=str(self.source);result['output']=str(self.out)
        if report and report.is_file():
            from report_advice import entries,target,assess
            data=json.loads(report.read_text(encoding='utf-8'))
            rows=list(entries(data));result['count']=len(rows)
            result['coverage']=data.get('coverage',{})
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
            if self.path!='/api/scan':return self.json(404,{'error':'Not found'})
            try:
                n=int(self.headers.get('Content-Length','0'))
                if not 0<n<=1024:raise ValueError('Invalid length')
                data=json.loads(self.rfile.read(n));ok=state.start(data.get('mode'))
                self.json(202 if ok else 409,{'started':ok})
            except (ValueError,TypeError,AttributeError):self.json(400,{'error':'Invalid request'})
    return Handler

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',required=True,type=Path);p.add_argument('--out',type=Path,default=Path.home()/'UniversalSentinel_Web_Reports')
    p.add_argument('--port',type=int,default=8000);p.add_argument('--container',action='store_true',help='Only for a container with localhost-only published port')
    a=p.parse_args();state=State(a.input,a.out)
    with ThreadingHTTPServer(('0.0.0.0' if a.container else '127.0.0.1',a.port),handler(state,a.port)) as server:
        print(f'Open http://127.0.0.1:{a.port}',flush=True)
        print('Local session token (enter in browser; do not share): '+state.token,flush=True)
        print('Authorized input:',state.source,flush=True)
        try:server.serve_forever()
        except KeyboardInterrupt:pass
if __name__=='__main__':main()
