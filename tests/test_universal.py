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
    def test_member_hash_detection(self):
        import hashlib
        payload=b'harmless synthetic hash fixture'
        self.sc.hashes[hashlib.sha256(payload).hexdigest()]='Synthetic member match'
        p=self.p/'members.zip'
        with zipfile.ZipFile(p,'w',compression=zipfile.ZIP_DEFLATED) as z:
            z.writestr('nested/setup.exe',payload)
            z.writestr('normal.txt',b'hello')
        r=self.sc.scan(p)
        self.assertEqual(r['status'],'Detection')
        m=r['archive_members'][0]
        self.assertEqual(m['status'],'Detection')
        self.assertEqual(m['sha256'],hashlib.sha256(payload).hexdigest())
        self.assertTrue(m['path'].endswith('!archive!nested/setup.exe'))
        self.assertEqual(r['archive_members'][1]['status'],'No indicators')
    def test_member_ai_alert_and_report(self):
        from report_advice import annotate,entries
        p=self.p/'model.zip'
        with zipfile.ZipFile(p,'w',compression=zipfile.ZIP_DEFLATED) as z:
            z.writestr('document.pdf',b'%PDF-1.4 harmless fixture')
        def mocked(data,name):
            self.assertTrue(data.startswith(b'%PDF-'))
            self.assertEqual(name,'document.pdf')
            return {'status':'evaluated','probability':.91,'threshold':.5,'dataset':'MOCK','model':'mock', 'prediction':'ML review'}
        self.sc.member_ai=mocked
        r=self.sc.scan(p);m=r['archive_members'][0]
        self.assertEqual(r['status'],'Review');self.assertEqual(m['status'],'Review')
        self.assertEqual(m['ml_score'],.91)
        d={'files':[r]};annotate(d)
        self.assertEqual(len(list(entries(d))),2)
        self.assertTrue(m['recommendation']['ai_evaluated'])
        self.assertIn('avoid extracting',m['recommendation']['reason'])
    def test_unsafe_path_no_extraction(self):
        p=self.p/'unsafe.zip'
        target=self.p/'outside.txt'
        with zipfile.ZipFile(p,'w') as z:z.writestr('../outside.txt',b'harmless')
        r=self.sc.scan(p)
        self.assertEqual(r['status'],'Review')
        self.assertFalse(target.exists())
        self.assertTrue(any('Unsafe archive' in f['name'] for f in r['archive_members'][0]['findings']))
    def test_budget_records_incomplete(self):
        p=self.p/'budget.zip'
        with zipfile.ZipFile(p,'w') as z:
            z.writestr('large.txt',b'abcde');z.writestr('small.txt',b'hi')
        with patch.object(u,'ARCHIVE_BUDGET',3):
            r=self.sc.scan(p)
        self.assertEqual(r['archive_members'][0]['status'],'Incomplete')
        self.assertEqual(r['archive_members'][1]['status'],'No indicators')
        self.assertTrue(r['warnings'])
    def test_nested_member_hash(self):
        import hashlib
        payload=b'nested harmless fixture'
        inner=io.BytesIO()
        with zipfile.ZipFile(inner,'w') as z:z.writestr('payload.bin',payload)
        p=self.p/'outer.zip'
        with zipfile.ZipFile(p,'w') as z:z.writestr('inner.zip',inner.getvalue())
        self.sc.hashes[hashlib.sha256(payload).hexdigest()]='Nested synthetic match'
        r=self.sc.scan(p)
        self.assertEqual(r['status'],'Detection')
        self.assertTrue(any(m['status']=='Detection' and 'inner.zip!payload.bin' in m['path'] for m in r['archive_members']))
    def test_member_ai_budget(self):
        p=self.p/'many.zip'
        with zipfile.ZipFile(p,'w') as z:
            for i in range(65):z.writestr(str(i)+'.pdf',b'%PDF-1.4 synthetic')
        self.sc.member_ai=lambda data,name:{'status':'evaluated','probability':.1,'threshold':.5}
        r=self.sc.scan(p)
        self.assertEqual(sum(m['engines']['EMBER_AI']['status']=='evaluated' for m in r['archive_members']),64)
        self.assertEqual(r['archive_members'][-1]['status'],'Incomplete')
if __name__=='__main__': unittest.main()
