import tempfile,unittest,sys
from pathlib import Path
from unittest.mock import patch
import desktop_v7 as gui
class SourcePreview(unittest.TestCase):
    def test_source_worker(self):
        with tempfile.TemporaryDirectory() as d,patch.object(gui,'PUBLIC',True),patch.object(gui,'SOURCE_PREVIEW',True):
            cmd=gui.build_command(d,'Safe demo');self.assertEqual(cmd[0],sys.executable);self.assertIn(str(gui.HOME/'scan_ai.py'),cmd);self.assertNotIn('--trusted-local-models',cmd)
            with self.assertRaises(ValueError):gui.build_command(d,'Quick scan',trusted=True)
