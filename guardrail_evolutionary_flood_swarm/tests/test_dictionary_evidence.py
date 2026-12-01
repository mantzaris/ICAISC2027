import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from gprme.dictionary_evidence import DictionaryDurableRecords,recover_dictionary,HEADER_SIZE,FRAME
from gprme.evidence import encode
from gprme.engine import Engine
from gprme.world import development_world
from gprme.serving import FixtureBackend
from gprme.schema import plan

class DictionaryEvidenceTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1]/'work');self.root=Path(self.tmp.name);self.dictionary=b'common event agent time requests observations evidence '*100
 def tearDown(self):self.tmp.cleanup()
 def test_exact_records_and_caller_mutation_isolation(self):
  path=self.root/'events.zdict';source={'event':'evidence','value':[.123,'unicode\u03bb'], 'nested':{'id':'r1'}};writer=DictionaryDurableRecords(path,self.dictionary);writer.append(source);source['value'].append('changed');writer.close()
  found=recover_dictionary(path,self.dictionary);self.assertEqual(found['records'],[json.loads(encode(writer[0]))]);self.assertEqual(found['truncated_tail_bytes'],0)
  with self.assertRaises(ValueError):recover_dictionary(path,b'wrong dictionary')
 def test_partial_tail_and_complete_corruption_detected(self):
  path=self.root/'events.zdict';writer=DictionaryDurableRecords(path,self.dictionary);writer.append({'event':'one'});writer.append({'event':'two','payload':'x'*100});writer.close();raw=path.read_bytes();first_end=HEADER_SIZE+FRAME.size+FRAME.unpack(raw[HEADER_SIZE:HEADER_SIZE+FRAME.size])[0]
  for remove in (1,5,10,len(raw)-first_end-1):
   cut=self.root/f'cut{remove}';cut.write_bytes(raw[:-remove]);result=recover_dictionary(cut,self.dictionary);self.assertEqual(result['records'],[{'event':'one'}]);self.assertEqual(result['truncated_tail_bytes'],len(raw)-remove-first_end)
  changed=bytearray(raw);changed[-3]^=1;bad=self.root/'corrupt';bad.write_bytes(changed)
  with self.assertRaises(ValueError):recover_dictionary(bad,self.dictionary)
 def test_uncertain_fsync_poisons_sink_and_failed_header_closes(self):
  path=self.root/'uncertain.zdict';writer=DictionaryDurableRecords(path,self.dictionary)
  with patch('gprme.dictionary_evidence.os.fsync',side_effect=OSError('disk error')):
   with self.assertRaises(OSError):writer.append({'event':'uncertain'})
  self.assertEqual(len(writer),0)
  with self.assertRaises(RuntimeError):writer.append({'event':'must not append after uncertain tail'})
  writer.close()
  with patch('gprme.dictionary_evidence.os.fsync',side_effect=OSError('header error')):
   with self.assertRaises(OSError):DictionaryDurableRecords(self.root/'badheader',self.dictionary)
 def test_actual_engine_stream_remains_lossless(self):
  engine=Engine(development_world(2300,8,'healthy'),FixtureBackend(lambda c:plan(c['time'],('wait',[]))))
  writer=DictionaryDurableRecords(self.root/'events.zdict',self.dictionary,engine.events);engine.events=writer
  try:engine.advance_until(1.)
  finally:engine.close();writer.close()
  found=recover_dictionary(writer.path,self.dictionary);self.assertEqual(found['records'],[json.loads(encode(r)) for r in writer]);self.assertEqual(found['records'][0]['kind'],'initialize')
if __name__=='__main__':unittest.main()
