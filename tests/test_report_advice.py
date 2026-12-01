import tempfile,unittest,csv
from pathlib import Path
from report_advice import assess,export
class AdviceTests(unittest.TestCase):
    def test_demo_not_removal(self):
        a=assess({'status':'Detection','findings':[{'kind':'signature'}]},True)
        self.assertEqual(a['priority'],'Demo')
        self.assertEqual(a['action'],'No removal')
    def test_ai_not_proof(self):
        r={'status':'Review','engines':{'EMBER_AI':{'status':'evaluated','probability':.9,'threshold':.5,'model':'test','xai':{'groups':[{'group':'bytes','probability_delta':.1}]}}}}
        a=assess(r);self.assertTrue(a['ai_evaluated']);self.assertEqual(a['priority'],'Review');self.assertIn('not proof',a['reason']);self.assertTrue(any('XAI' in x for x in a['evidence']))
    def test_warning(self):
        self.assertEqual(assess({'status':'No indicators','warnings':['missing']})['priority'],'Incomplete')
    def test_system_app(self):
        a=assess({'system':True,'files':[{'findings':[{'kind':'signature','name':'test'}]}]})
        self.assertIn('never remove system',a['reason'])
    def test_export(self):
        with tempfile.TemporaryDirectory() as d:
            data={'files':[{'path':'=unsafe','status':'No indicators'}]}
            export(d,data)
            with (Path(d)/'recommendations.csv').open(encoding='utf-8-sig') as f: row=next(csv.DictReader(f))
            self.assertEqual(row['path_or_package'],"'=unsafe");self.assertIn('recommendation',data['files'][0])
