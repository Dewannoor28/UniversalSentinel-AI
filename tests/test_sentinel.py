import argparse
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import sys
import zipfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import sentinel as s

class Tests(unittest.TestCase):
    def engine(self, hashes=None):
        return s.Engine(argparse.Namespace(rules=str(s.HOME/'rules/rules.json'),hashes=hashes or str(s.HOME/'rules/sha256.txt'),clamav=False,yara=None,vt=False,vt_limit=0))
    def record(self, engine, path):
        return s.verdict({'files':[engine.scan(path)],'errors':[]})
    def test_fixtures(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);s.make_demo(p);e=self.engine()
            expected={'normal_fixture.apk':'No indicators','test_indicator_fixture.apk':'Test indicator','review_fixture.apk':'High review','broken_fixture.apk':'Incomplete'}
            for name,status in expected.items(): self.assertEqual(self.record(e,p/name)['status'],status)
    def test_hash_match(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);s.make_demo(p);f=p/'normal_fixture.apk';h=p/'test_hashes.txt';h.write_text(s.digest(f)+' Synthetic fixture test only\n')
            self.assertEqual(self.record(self.engine(str(h)),f)['status'],'Detection')
    def test_nested_config(self):
        import io
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'nested.apk';b=io.BytesIO()
            with zipfile.ZipFile(b,'w') as z:z.writestr('payload.cfg','ANDROID_SENTINEL_SAFE_TEST_MARKER')
            with zipfile.ZipFile(p,'w') as z:z.writestr('assets/blob.bin',b.getvalue())
            r=self.engine().scan(p)
            self.assertTrue(any('blob.bin!/payload.cfg' in f['evidence'] for f in r['findings']))
    def test_safe_paths(self):
        self.assertTrue(s.valid_apk_path('/data/app/~~a==/com.test-a==/base.apk'))
        for path in ['/data/app/../../secret.apk','/data/app/a;id.apk','/data/app/a.txt','/data/app/./x.apk']:
            self.assertFalse(s.valid_apk_path(path))
    def test_inventory_mock(self):
        dev=s.Device.__new__(s.Device);dev.warnings=[]
        def query(*args):
            if args==('pm','list','users'): return 'Users:\n UserInfo{0:Owner:13} running\n UserInfo{10:Work:30}'
            if args==('pm','list','packages','--apex-only'): return 'package:com.android.apex'
            if args[:3]==('pm','list','packages'):
                if '-u' in args:return 'package:com.example.browser\npackage:com.example.service\npackage:com.example.removed'
                if '-s' in args:return 'package:com.example.service'
                if '-d' in args:return 'package:com.example.service'
                return 'package:com.example.browser\npackage:com.example.service'
            if args[:3]==('cmd','package','query-activities'): return 'com.example.browser/.MainActivity'
            if args[:2]==('pm','path'):return 'package:/data/app/'+args[-1]+'/base.apk\npackage:/data/app/'+args[-1]+'/split_config.en.apk'
            raise AssertionError(args)
        dev.query=query
        records,known,apex,users=dev.inventory();r={x['package']:x for x in records}
        self.assertEqual(users,[0,10]);self.assertEqual(len(r),2);self.assertEqual(len(r['com.example.browser']['paths']),2)
        self.assertTrue(all(u['launcher'] is False and u['disabled'] is True for u in r['com.example.service']['users']))
        self.assertEqual(len(known),2);self.assertEqual(apex,['com.android.apex'])
    def test_csv_safe(self):
        self.assertEqual(s.csv_safe('=1+1'),"'=1+1")
    def test_root_not_enabled_by_default(self):
        dev=s.Device.__new__(s.Device);dev.root=False
        self.assertEqual(dev.orphan_paths(set()),[])

if __name__=='__main__':unittest.main()
