import unittest, tempfile, types, zipfile, io
from pathlib import Path
from unittest.mock import patch
import universal as u
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.p=Path(self.tmp.name)
        self.args=types.SimpleNamespace(hashes=u.HOME/'rules/sha256.txt',clamav=False,yara=None,model=None,vt=False,apk_manifest=False,max_mb=1)
        self.sc=u.Scanner(self.args)
    def test_demo(self):
        folder=self.p/'demo'; u.demo(folder); self.sc.hashes[u.sentinel.digest(folder/'local-hash-demo.txt')]='Synthetic'
        self.assertEqual({p.name:self.sc.scan(p)['status'] for p in folder.iterdir()},{'normal.txt':'No indicators','.hidden-config.json':'Test marker','review.zip':'Review','broken.apk':'Incomplete','local-hash-demo.txt':'Detection'})
    def test_nested(self):
        inner=io.BytesIO()
        with zipfile.ZipFile(inner,'w') as z:z.writestr('hidden/config.json',u.MARKER)
        p=self.p/'a.zip'
        with zipfile.ZipFile(p,'w') as z:z.writestr('nested.zip',inner.getvalue())
        r=self.sc.scan(p); self.assertEqual(r['status'],'Test marker'); self.assertTrue(any('nested.zip' in f['evidence'] for f in r['findings']))
    def test_size(self):
        p=self.p/'large'; p.write_bytes(b'0'*(1024*1024+1)); self.assertEqual(self.sc.scan(p)['status'],'Incomplete')
    def test_walk(self):
        f=self.p/'.hidden'; f.write_text('x'); excluded=self.p/'excluded'; excluded.mkdir(); (excluded/'file').write_text('x')
        c={'walk_errors':0,'skipped_paths':0,'examples':[]}; self.assertEqual(list(u.walk([self.p],[excluded],c)),[f]); self.assertTrue(self.sc.scan(f)['hidden'])
    def test_engine_error(self):
        p=self.p/'file'; p.write_text('hello'); self.args.clamav=True; self.sc.clam='fake-clam'
        with patch('universal.command',return_value=(2,'','database missing')): self.assertEqual(self.sc.scan(p)['status'],'Incomplete')
    def test_clam_signature(self):
        p=self.p/'file'; p.write_text('hello'); self.sc.clam='fake-clam'
        with patch('universal.command',return_value=(1,'file: Synthetic.Unit.Test FOUND','')): self.assertEqual(self.sc.scan(p)['status'],'Detection')
    def test_platform_roots(self):
        for osname in ['Windows','Linux','Darwin']:
            with patch('universal.platform.system',return_value=osname):
                for m in ['quick','deep','full','browser','startup']: self.assertTrue(u.roots_for(m))
    def test_no_exec(self):
        p=self.p/'script.sh'; target=self.p/'should-not-exist'; p.write_text('#!/bin/sh\ntouch '+str(target)); self.sc.scan(p); self.assertFalse(target.exists())
    def test_low_indicator(self):
        p=self.p/'a.txt'; p.write_text('eval(x)'); self.assertEqual(self.sc.scan(p)['status'],'Review')
if __name__=='__main__': unittest.main()
