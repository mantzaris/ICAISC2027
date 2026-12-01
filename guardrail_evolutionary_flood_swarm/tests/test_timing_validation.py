"""Synthetic wiring/statistics checks only; no live model or transfer evidence."""
import contextlib,importlib.util,io,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from gprme.cli import main
from tests.test_timing import SyntheticTransport,kernel,world
ROOT=Path(__file__).resolve().parents[1]
class Meter:
    def __init__(self,*args,**kw):pass
    def start(self):return self
    def stop(self):pass
    def summary(self):return {'allocated_gpu_seconds':0,'allocation_time_definition':'synthetic fixture only','gpu_energy_joules':None,'energy_method':'not_measured'}
class ValidationTests(unittest.TestCase):
    def test_cli_wraps_transport_after_pinning_and_preserves_raw_stream(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp);install=p/'installation.json';install.write_text('{}')
            raw=SyntheticTransport();k=kernel(raw);k.write(p/'kernel.json')
            verification={'installation_sha256':'synthetic','scope':'synthetic unit test','installation':{'gpu_uuid':'synthetic'}}
            with patch('gprme.cli.verify_installation',return_value=verification),patch('gprme.cli.VLLMBackend',return_value=raw),patch('gprme.cli.GPUTelemetry',Meter),patch('gprme.cli.development_world',return_value=world(2,.5)),contextlib.redirect_stdout(io.StringIO()):
                code=main(['episode','--backend','vllm','--out',str(p/'attempt'),'--model-revision','synthetic','--tokenizer-revision','synthetic','--tokenizer-path','synthetic','--installation-manifest',str(install),'--timing-mode','calibrated','--latency-kernel',str(p/'kernel.json'),'--latency-kernel-sha256',k.sha256])
            self.assertEqual(code,0)
            m=json.loads((p/'attempt/metrics.json').read_text());self.assertEqual(m['physics_steps'],5)
            rows=[json.loads(l) for l in (p/'attempt/model_raw.stream.jsonl').read_text().splitlines()]
            life=[json.loads(l) for l in (p/'attempt/model_lifecycle.stream.jsonl').read_text().splitlines()]
            self.assertEqual(len(rows),2);self.assertEqual(len([r for r in life if r['event']=='virtual_inference_scheduled']),2)
            self.assertTrue(all(r['server_request'] is False for r in rows));self.assertFalse(m['latency_calibrated'])
    def test_stratified_interval_retains_systematic_bias(self):
        spec=importlib.util.spec_from_file_location('_timing_analysis',ROOT/'analysis/analyze_timing_validation.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        pairs=[{'regime':r,'x':.03} for r in ['healthy','partition','host','mixed'] for _ in range(3)]
        lo,hi=module.intervals(pairs,'x',100,7);self.assertAlmostEqual(lo,.03);self.assertAlmostEqual(hi,.03);self.assertGreater(lo,.02)
        with self.assertRaisesRegex(AssertionError,'balanced'):module.intervals(pairs[:-1],'x',100,7)
if __name__=='__main__':unittest.main()
