import unittest, tempfile, json, io
from pathlib import Path
from unittest.mock import patch
from combined_reputation import combine, write_combined, valid_key, test_connection

class CombinedTests(unittest.TestCase):
    def test_combined_is_not_local_signature(self):
        data={'mode':'folder','files':[{'path':'safe.pdf','sha256':'a'*64,'status':'No indicators','findings':[],'warnings':[],'engines':{}}]}
        body=json.dumps({'data':{'attributes':{'last_analysis_stats':{'malicious':2,'undetected':55}}}}).encode()
        with tempfile.TemporaryDirectory() as d:
            cache=Path(d)/'cache'
            with patch('urllib.request.urlopen',return_value=io.BytesIO(body)) as call:
                r=combine(data,'b'*64,1,'all',cache)
                self.assertEqual(call.call_count,1)
            self.assertEqual(data['files'][0]['engines'],{})
            self.assertEqual(r['files'][0]['status'],'No indicators')
            self.assertEqual(r['files'][0]['recommendation']['priority'],'Review')
            self.assertEqual(r['reputation_summary']['new_requests'],1)
            p=Path(d)/'report.json';p.write_text(json.dumps(data))
            out=write_combined(p,r)
            self.assertEqual(json.loads(p.read_text()),data)
            self.assertEqual(out.name,'combined_report.json')
            self.assertNotIn('b'*64,out.read_text())
    def test_unknown_and_budget_not_clean_verdict(self):
        data={'mode':'folder','files':[{'path':'sample.apk','sha256':'a'*64,'status':'No indicators','engines':{}}]}
        with tempfile.TemporaryDirectory() as d:
            with patch('urllib.request.urlopen') as call:
                r=combine(data,'b'*64,0,'all',Path(d)/'cache')
                call.assert_not_called()
            self.assertIn('not a benign verdict',' '.join(r['files'][0]['recommendation']['evidence']))
            self.assertEqual(r['files'][0]['engines']['VirusTotal']['status'],'local session budget reached')
    def test_demo_never_queries(self):
        with self.assertRaises(ValueError):combine({'mode':'demo'},'b'*64)
    def test_key_shape(self):
        self.assertTrue(valid_key('A'*64));self.assertFalse(valid_key('no'))
