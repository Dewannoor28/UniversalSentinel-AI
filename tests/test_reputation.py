import tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from reputation import round_robin, Reputation
class ReputationTests(unittest.TestCase):
    def test_fair_order(self):
        self.assertEqual(list(round_robin([[1,3,5],[2,4],[6]])),[1,2,6,3,4,5])
    def test_zero_budget(self):
        with tempfile.TemporaryDirectory() as d:
            r=Reputation(Path(d)/'cache','fake',0)
            with patch('urllib.request.urlopen') as call:
                self.assertEqual(r.lookup('a'*64)['status'],'local session budget reached');call.assert_not_called()
            r.close()
    def test_cache_and_spacing(self):
        import io,json
        with tempfile.TemporaryDirectory() as d:
            r=Reputation(Path(d)/'cache','fake',4)
            body=json.dumps({'data':{'attributes':{'last_analysis_stats':{'malicious':2}}}}).encode()
            with patch('urllib.request.urlopen',return_value=io.BytesIO(body)) as call:
                self.assertEqual(r.lookup('a'*64)['status'],'found')
                self.assertTrue(r.lookup('a'*64)['cached'])
                self.assertEqual(r.lookup('b'*64)['status'],'local rate wait')
                self.assertEqual(call.call_count,1)
            r.close()
    def test_provider_limit_stops_requests(self):
        import urllib.error
        with tempfile.TemporaryDirectory() as d:
            r=Reputation(Path(d)/'cache','fake',4)
            with patch('urllib.request.urlopen',side_effect=urllib.error.HTTPError('https://example.invalid',429,'quota',None,None)) as call:
                self.assertEqual(r.lookup('a'*64)['status'],'HTTP 429')
                self.assertEqual(r.lookup('b'*64)['status'],'provider paused')
                self.assertEqual(call.call_count,1)
            r.close()
