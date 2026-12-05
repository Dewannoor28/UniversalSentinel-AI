"""Optional loopback-only browser session owned by a source desktop process."""
import sys, threading
from http.server import ThreadingHTTPServer
from web_server import State, handler

class LocalWebSession:
    def __init__(self,source,out,trusted_project=None):
        if getattr(sys,'frozen',False):raise RuntimeError('Web view requires source Python environment.')
        self.state=State(source,out,trusted_project)
        self.server=ThreadingHTTPServer(('127.0.0.1',0),handler(self.state,0))
        port=self.server.server_address[1]
        self.server.RequestHandlerClass=handler(self.state,port)
        self.url=f'http://127.0.0.1:{port}'
        self.token=self.state.token
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True)
        self.thread.start()
    def stop(self):
        with self.state.lock:
            if self.state.job['status']=='running':return False
            if self.state.closed:return True
            self.state.closed=True;self.state.config=None
        self.server.shutdown();self.server.server_close();self.thread.join(timeout=2)
        return True
