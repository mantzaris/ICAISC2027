import json,subprocess,sys,unittest
from pathlib import Path

class SelectionLauncherTests(unittest.TestCase):
    def test_unfilled_default_blocks_before_any_validation_access(self):
        root=Path(__file__).resolve().parents[1]
        result=subprocess.run([sys.executable,str(root/'scripts/run_final_selection.py')],cwd=root,text=True,capture_output=True,check=True)
        record=json.loads(result.stdout)
        self.assertEqual(record['status'],'blocked_before_validation_access')
        self.assertEqual((record['actual_model_requests'],record['policy_episodes']),(0,0))
        self.assertTrue(record['missing_prerequisites'])
if __name__=='__main__':unittest.main()
