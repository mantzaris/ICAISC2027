import math
import gzip
import hashlib
import json
import tempfile
from pathlib import Path
import unittest
from gprme.replay import GaugeRecord,GaugeReplay,ReplayWorld,ReplayUnavailable,load_replay
from gprme.snapshot import encode,decode
from gprme.world import Body

class ReplayTests(unittest.TestCase):
    def make(self,values=((0,1.),(10,9.),(20,None),(40,4.))):
        records=tuple(GaugeRecord(str(i),t,str(t),v,'ft','Approved',None,None) for i,(t,v) in enumerate(values))
        return GaugeReplay('fixture','development','USGS-x','00065',records,0,60,60,15,10,'manifest','records')
    def test_no_future_interpolation_or_outcome_normalization(self):
        replay=self.make()
        self.assertEqual(replay.lookup(9.999).value,1.)
        self.assertEqual(replay.lookup(10).value,9.)
        changed=self.make(((0,1.),(10,999.),(20,None),(40,4.)))
        self.assertEqual(changed.normalized_value(5),replay.normalized_value(5))
        self.assertAlmostEqual(replay.normalized_value(5),.5+math.atan(.1)/math.pi)
    def test_missing_record_and_long_gap_are_not_filled(self):
        replay=self.make()
        for time in (20,30,56,61,-1):
            with self.assertRaises(ReplayUnavailable):replay.lookup(time)
        self.assertEqual(replay.lookup(40).value,4.)
    def test_pre_first_observation_unavailable(self):
        with self.assertRaises(ReplayUnavailable):self.make(((5,1.),(10,2.))).lookup(0)
    def test_time_acceleration_and_source_age_are_explicit(self):
        replay=GaugeReplay('x','development','USGS-x','00065',self.make().records,0,60,6,15,10,'m','r')
        self.assertEqual(replay.lookup(1).value,9.)
        self.assertEqual(replay.metadata(1.5)['source_age_seconds'],5.)
        self.assertEqual(replay.metadata(1)['source_seconds_per_simulation_second'],10.)
    def test_snapshot_preserves_truth_and_provenance(self):
        world=ReplayWorld(1,[Body('h0',1,1)],[],horizon=60,replay=self.make())
        restored=decode(encode(world))
        self.assertIsInstance(restored,ReplayWorld)
        self.assertEqual(world.truth(0,0,9),restored.truth(39,39,9))
        self.assertEqual(world.measurement_metadata(0,0,10),restored.measurement_metadata(1,1,10))
        self.assertFalse(restored.measurement_available(0,0,20))
    def test_heldout_requires_exact_frozen_manifest_and_checks_record_hashes(self):
        root=Path(__file__).resolve().parents[1]
        (root/'work').mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=root/'work') as temp:
            base=Path(temp);(base/'data/manifests').mkdir(parents=True)
            selection={'coverage_policy':{'maximum_replay_hold_seconds':1800},'normalization':{'scale_by_parameter':{'00065':10}}}
            selection_bytes=json.dumps(selection).encode();(base/'selection.json').write_bytes(selection_bytes)
            row={'observation_id':'fixture','time':'2020-01-01T00:00:00Z','value':1.,'unit':'ft','approval_status':'Approved','qualifier':None,'last_modified':None,'station_id':'USGS-x','parameter_code':'00065'}
            raw=(json.dumps(row)+'\n').encode();encoded=gzip.compress(raw);(base/'records.gz').write_bytes(encoded)
            manifest={'status':'frozen_event_split_data_acquired_coverage_only','selection_path':'selection.json','selection_sha256':hashlib.sha256(selection_bytes).hexdigest(),'events':[{'id':'test','split':'heldout_external','monitoring_location_id':'USGS-x','start':'2020-01-01','end':'2020-01-02','replay_parameter':'00065','selected_series':{'00065':'s'},'series':[{'parameter_code':'00065','time_series_id':'s','path':'records.gz','sha256':hashlib.sha256(encoded).hexdigest(),'decoded_sha256':hashlib.sha256(raw).hexdigest()}]}]}
            path=base/'data/manifests/usgs_data_manifest.json';path.write_text(json.dumps(manifest))
            with self.assertRaises(PermissionError):load_replay(base,'test')
            protocol=base/'protocol.json';protocol.write_text(json.dumps({'status':'DRAFT','usgs_data_manifest_sha256':hashlib.sha256(path.read_bytes()).hexdigest()}))
            with self.assertRaises(PermissionError):load_replay(base,'test',frozen_protocol_path=protocol)
            protocol.write_text(json.dumps({'status':'FROZEN','usgs_data_manifest_sha256':hashlib.sha256(path.read_bytes()).hexdigest()}))
            self.assertEqual(load_replay(base,'test',frozen_protocol_path=protocol).lookup(0).value,1.)
            (base/'records.gz').write_bytes(encoded+b'tamper')
            with self.assertRaises(ValueError):load_replay(base,'test',frozen_protocol_path=protocol)

    def test_noncausal_record_order_and_nonfinite_values_rejected(self):
        with self.assertRaises(ValueError):self.make(((10,1.),(0,2.)))
        with self.assertRaises(ValueError):self.make(((0,math.nan),(1,2.)))

if __name__=='__main__':unittest.main()
