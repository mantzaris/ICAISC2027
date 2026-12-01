import gzip
import json
from pathlib import Path
import tempfile
import unittest
from gprme.compressed_evidence import CompressedDurableRecords,recover_compressed

class CompressedEvidenceTests(unittest.TestCase):
    def test_standard_read_and_no_mutable_alias(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'raw.jsonl.gz';sink=CompressedDurableRecords(p)
            value={'data':[1]};sink.append(value);value['data'].append(2);sink.append({'x':'λ'});sink.close()
            with gzip.open(p,'rt') as f:rows=[json.loads(x) for x in f]
            self.assertEqual(rows,[{'data':[1]},{'x':'λ'}]);self.assertEqual(rows,list(sink))
            self.assertEqual(recover_compressed(p)['records'],rows)
            with self.assertRaises(FileExistsError):CompressedDurableRecords(p)
    def test_every_truncated_final_member_preserves_exact_prefix(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'raw';sink=CompressedDurableRecords(p);sink.append({'first':1});boundary=p.stat().st_size
            sink.append({'second':'x'*1000});sink.close();raw=p.read_bytes()
            for n in range(boundary+1,len(raw)):
                q=Path(d)/str(n);q.write_bytes(raw[:n]);r=recover_compressed(q)
                self.assertEqual(r['records'],[{'first':1}]);self.assertEqual(r['truncated_tail_bytes'],n-boundary)
                self.assertEqual(r['status'],'requires_inspection')
    def test_corrupt_complete_member_fails_closed(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'raw';sink=CompressedDurableRecords(p);sink.append({'first':1});sink.close()
            raw=bytearray(p.read_bytes());raw[-8]^=1;p.write_bytes(raw)
            with self.assertRaises(ValueError):recover_compressed(p)
if __name__=='__main__':unittest.main()
