import json
from pathlib import Path
import tempfile
import unittest
from gprme.source_bundle import capture_source
class SourceBundleTests(unittest.TestCase):
    def test_exact_bytes_and_exclusive_destination(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);package=root/'src/gprme';package.mkdir(parents=True)
            (package/'a.py').write_text('value = 1\n')
            hashes=capture_source(root,root/'frozen')
            self.assertEqual((root/'frozen/gprme/a.py').read_bytes(),(package/'a.py').read_bytes())
            self.assertEqual(json.loads((root/'frozen/capture.json').read_text())['status'],'verified_immutable_source')
            self.assertIn('a.py',hashes)
            with self.assertRaises(FileExistsError):capture_source(root,root/'frozen')
    def test_syntax_failure_has_retained_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);package=root/'src/gprme';package.mkdir(parents=True)
            (package/'a.py').write_text('return 3\n')
            with self.assertRaises(SyntaxError):capture_source(root,root/'failed')
            self.assertEqual(json.loads((root/'failed/capture.json').read_text())['status'],'capture_failed')
            self.assertTrue((root/'failed/gprme/a.py').exists())
if __name__=='__main__':unittest.main()
