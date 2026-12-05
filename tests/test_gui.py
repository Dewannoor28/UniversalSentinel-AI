import tempfile,unittest,sys
from pathlib import Path
from unittest.mock import patch
import desktop as g
class Commands(unittest.TestCase):
    def test_check_requires_consent(self):
        with self.assertRaises(ValueError):g.build_command('.', 'AI compatibility')
    def test_custom_path(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'a b.txt';p.write_text('safe')
            with patch.object(g,'worker_python',return_value=Path(sys.executable)):
                cmd=g.build_command(d,'Custom file / folder',str(p),True,True,False,15)
            self.assertEqual(Path(cmd[cmd.index('--path')+1]).resolve(),p.resolve());self.assertIn('--trusted-local-models',cmd);self.assertIn('--xai',cmd);self.assertIn('15',cmd)
    def test_multi_file(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'a.apk';q=Path(d)/'b.zip';p.touch();q.touch()
            cmd=g.build_command(d,'Custom file / folder',[str(p),str(q)])
            self.assertEqual(cmd.count('--path'),2)
    def test_apk_args(self):
        with tempfile.TemporaryDirectory() as d:
            with patch.object(g,'worker_python',return_value=Path(sys.executable)):
                cmd=g.build_command(d,'APK folder',d)
            self.assertEqual(cmd[cmd.index('--folder')+1],str(Path(d).resolve()))
            self.assertNotIn('--root',cmd)
    def test_demo_does_not_activate_external_engine(self):
        cmd=g.build_command('.','Safe demo',clam=True)
        self.assertNotIn('--clamav',cmd)
if __name__=='__main__':unittest.main()
