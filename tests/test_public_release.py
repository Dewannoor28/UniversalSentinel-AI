import tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import desktop_v7 as gui

class PublicTest(unittest.TestCase):
    def test_public_without_external_python(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); worker=root/'worker'/('sentinel-worker.exe' if gui.os.name=='nt' else 'sentinel-worker');worker.parent.mkdir();worker.touch()
            with patch.object(gui,'PUBLIC',True),patch.object(gui,'PUBLIC_HOME',root),patch.object(gui,'PUBLIC_AI',False),patch.object(gui,'worker_python',side_effect=AssertionError('Must not use Python')):
                cmd=gui.build_command(root/'reports','Quick scan')
                self.assertEqual(cmd[0],str(worker)); self.assertNotIn('--trusted-local-models',cmd)
                with self.assertRaises(ValueError):gui.build_command(root/'reports','Quick scan',trusted=True)
    def test_missing_worker(self):
        with tempfile.TemporaryDirectory() as d,patch.object(gui,'PUBLIC',True),patch.object(gui,'PUBLIC_HOME',Path(d)):
            with self.assertRaises(ValueError):gui.build_command(d,'Quick scan')
    def test_public_ai_opt_in(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); worker=root/'worker'/('sentinel-worker.exe' if gui.os.name=='nt' else 'sentinel-worker');worker.parent.mkdir();worker.touch()
            with patch.object(gui,'PUBLIC',True),patch.object(gui,'PUBLIC_HOME',root),patch.object(gui,'PUBLIC_AI',True):
                self.assertIn('--trusted-local-models',gui.build_command(root,'AI compatibility',trusted=True))
                with self.assertRaises(ValueError):gui.build_command(root,'AI compatibility')
if __name__=='__main__':unittest.main()
