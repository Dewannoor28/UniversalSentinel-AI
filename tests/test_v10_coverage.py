import csv,json,os,subprocess,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import desktop_v7 as gui
import scan_progress
ROOT=Path(__file__).resolve().parents[1]
class CoverageTests(unittest.TestCase):
    def test_default_limits(self):
        with tempfile.TemporaryDirectory() as d:
            for mode,limit in [('Custom file / folder','0'),('Bounded system scan','0'),('Deep scan','0'),('Quick scan','10000')]:
                cmd=gui.build_command(d,mode,d);self.assertEqual(cmd[cmd.index('--max-files')+1],limit)
    def run_scan(self,base,limit=None,stop=False):
        base=Path(base);target=base/'files';target.mkdir();out=base/'reports'
        for i in range(4):(target/f'{i}.txt').write_text('harmless')
        (target/'bad.apk').write_text('not an archive')
        env=os.environ.copy();env.pop('SENTINEL_SCAN_CONTROL',None)
        if stop:
            control=base/'stop';control.write_text('stop');env['SENTINEL_SCAN_CONTROL']=str(control)
        args=[sys.executable,str(ROOT/'scan_ai.py'),'--project',str(base),'desktop','folder','--path',str(target),'--out',str(out)]
        if limit is not None:args+=['--max-files',str(limit)]
        proc=subprocess.run(args,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,encoding='utf8',timeout=30)
        self.assertEqual(proc.returncode,130 if stop else 0,proc.stderr);self.assertIn('Report folder:',proc.stdout);self.assertIn('SCAN_PROGRESS',proc.stdout)
        p=next(out.glob('scan_*'));d=json.loads((p/'report.json').read_text());c=d['coverage'];
        with (p/'incomplete_skipped_pending.csv').open(encoding='utf-8-sig') as f: rows=list(csv.DictReader(f))
        self.assertEqual(c['discovered_files'],5);self.assertEqual(c['processed_files']+c['pending_files'],5);self.assertEqual(len((p/'scan_journal.jsonl').read_text().splitlines()),c['processed_files']);return c,rows
    def test_no_limit(self):
        with tempfile.TemporaryDirectory() as d:
            c,rows=self.run_scan(d);self.assertEqual(c['processed_files'],5);self.assertEqual(c['pending_files'],0);self.assertTrue(any('bad.apk' in r['path_or_package'] for r in rows))
    def test_pending_limit(self):
        with tempfile.TemporaryDirectory() as d:
            c,rows=self.run_scan(d,2);self.assertEqual(c['pending_files'],3);self.assertEqual(sum(r['status']=='Pending' for r in rows),3)
    def test_stop_report(self):
        with tempfile.TemporaryDirectory() as d:
            c,rows=self.run_scan(d,stop=True);self.assertTrue(c['interrupted']);self.assertEqual(c['pending_files'],5);self.assertEqual(len(rows),5)
    def test_review_with_warning(self):
        self.assertEqual(list(scan_progress.coverage_rows({'files':[{'path':'test','status':'Review','warnings':['partial']}]})),[('test','Review','partial')])
    def test_excluded_path(self):
        self.assertEqual(list(scan_progress.coverage_rows({'coverage':{'issues':[{'path':'folder','status':'Skipped','reason':'exclusion'}]}})),[('folder','Skipped','exclusion')])
