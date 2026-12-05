import json, tempfile, threading, unittest, urllib.request, urllib.error
from http.server import ThreadingHTTPServer
from pathlib import Path
from web_server import State,handler
class WebTests(unittest.TestCase):
    def test_auth_and_demo(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);source=root/'input';source.mkdir();(source/'benign.txt').write_text('Harmless sample')
            state=State(source,root/'out')
            server=ThreadingHTTPServer(('127.0.0.1',0),handler(state,0))
            port=server.server_address[1];server.RequestHandlerClass=handler(state,port)
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            base=f'http://127.0.0.1:{port}'
            try:
                with self.assertRaises(urllib.error.HTTPError):
                    urllib.request.urlopen(base+'/api/status')
                hdr={'X-Local-Token':state.token}
                with urllib.request.urlopen(urllib.request.Request(base+'/api/status',headers=hdr)) as r:
                    self.assertEqual(json.load(r)['status'],'ready')
                with self.assertRaises(urllib.error.HTTPError):
                    urllib.request.urlopen(urllib.request.Request(base+'/api/scan',data=b'{"mode":"demo"}',headers=hdr))
                import time
                hdr.update({'Origin':base,'Content-Type':'application/json'})
                with urllib.request.urlopen(urllib.request.Request(base+'/api/scan',data=b'{"mode":"demo"}',headers=hdr)) as r:self.assertEqual(r.status,202)
                deadline=time.monotonic()+20
                while time.monotonic()<deadline and state.snapshot()['status']=='running':time.sleep(.1)
                self.assertEqual(state.snapshot()['status'],'completed')
                self.assertGreater(state.snapshot()['count'],0)
                with urllib.request.urlopen(urllib.request.Request(base+'/api/scan',data=b'{"mode":"folder"}',headers=hdr)) as r:self.assertEqual(r.status,202)
                deadline=time.monotonic()+20
                while time.monotonic()<deadline and state.snapshot()['status']=='running':time.sleep(.1)
                self.assertEqual(state.snapshot()['status'],'completed')
                self.assertEqual(state.snapshot()['count'],1)
                drop_headers=dict(hdr,**{'X-File-Name':'..%2Fsample.apk','Content-Type':'application/octet-stream'})
                with urllib.request.urlopen(urllib.request.Request(base+'/api/drop',data=b'Harmless APK fixture',headers=drop_headers)) as r:self.assertEqual(r.status,202)
                deadline=time.monotonic()+20
                while time.monotonic()<deadline and state.snapshot()['status']=='running':time.sleep(.1)
                self.assertEqual(state.snapshot()['status'],'completed')
                self.assertEqual(state.snapshot()['count'],1)
                self.assertIn('000_sample.apk',state.snapshot()['rows'][0]['path'])
            finally:server.shutdown();server.server_close();thread.join()

    def test_optional_web_session(self):
        from local_web_session import LocalWebSession
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);source=root/'input';source.mkdir()
            session=LocalWebSession(source,root/'out')
            try:
                with urllib.request.urlopen(session.url+'/') as r:self.assertEqual(r.status,200)
                hdr={'X-Local-Token':session.token}
                with urllib.request.urlopen(urllib.request.Request(session.url+'/api/status',headers=hdr)) as r:self.assertEqual(json.load(r)['status'],'ready')
                self.assertTrue(session.stop());self.assertFalse(session.state.reserve())
            finally:session.stop()
