"""Causal station-stream replay; spatial motion/network remain explicitly synthetic.

Historical USGS values can include later revisions. Availability at observation
time is a modeling assumption, not a claim about actual USGS publication latency.
"""
from bisect import bisect_right
from dataclasses import dataclass, field
from datetime import datetime
import gzip
import hashlib
import json
import math
from pathlib import Path
from .world import World

class ReplayUnavailable(ValueError):
    """No valid past measurement exists within the declared hold interval."""

@dataclass(frozen=True)
class GaugeRecord:
    observation_id: str
    source_time: float
    source_time_iso: str
    value: float | None
    unit: str
    approval_status: str | None
    qualifier: object
    last_modified: str | None

@dataclass(frozen=True)
class GaugeReplay:
    event_id: str
    split: str
    station_id: str
    parameter_code: str
    records: tuple
    source_start: float
    source_end: float
    simulation_horizon: float
    maximum_hold_seconds: float
    normalization_scale: float
    data_manifest_sha256: str
    records_sha256: str
    _times: tuple = field(init=False, repr=False)

    def __post_init__(self):
        if not self.records or self.source_end <= self.source_start:
            raise ValueError('replay needs records and a nonempty source interval')
        if not all(math.isfinite(x) and x > 0 for x in
                   (self.simulation_horizon,self.maximum_hold_seconds,self.normalization_scale)):
            raise ValueError('invalid replay time/normalization constants')
        times=tuple(row.source_time for row in self.records)
        if any(not math.isfinite(x) for x in times) or any(a>=b for a,b in zip(times,times[1:])):
            raise ValueError('replay observations must be strictly time ordered')
        if any(row.value is not None and not math.isfinite(row.value) for row in self.records):
            raise ValueError('nonfinite USGS value must be represented as missing')
        object.__setattr__(self,'_times',times)

    def source_clock(self, simulation_time):
        if not math.isfinite(simulation_time) or not 0 <= simulation_time <= self.simulation_horizon+1e-9:
            raise ReplayUnavailable('simulation time outside declared replay window')
        return self.source_start + simulation_time*(self.source_end-self.source_start)/self.simulation_horizon

    def lookup(self, simulation_time):
        now=self.source_clock(simulation_time)
        index=bisect_right(self._times,now)-1
        if index<0: raise ReplayUnavailable('no past observation')
        record=self.records[index]
        # An explicitly missing observation supersedes prior values. Never jump
        # across it, backfill from a future value, or hide a long observation gap.
        if record.value is None: raise ReplayUnavailable('latest recorded observation is missing')
        if now-record.source_time>self.maximum_hold_seconds+1e-9:
            raise ReplayUnavailable('latest observation exceeds maximum hold')
        return record

    def normalized_value(self, simulation_time):
        value=self.lookup(simulation_time).value
        return .5+math.atan(value/self.normalization_scale)/math.pi

    def metadata(self, simulation_time):
        row=self.lookup(simulation_time);now=self.source_clock(simulation_time)
        return {'source':'USGS_observed_station_stream','event_id':self.event_id,
                'station_id':self.station_id,'parameter_code':self.parameter_code,
                'observation_id':row.observation_id,'source_time':row.source_time_iso,
                'source_age_seconds':now-row.source_time,'raw_value':row.value,'unit':row.unit,
                'approval_status':row.approval_status,'qualifier':row.qualifier,
                'last_modified':row.last_modified,'transform':'0.5+atan(value/scale)/pi',
                'transform_scale':self.normalization_scale,
                'source_seconds_per_simulation_second':(self.source_end-self.source_start)/self.simulation_horizon,
                'availability_assumption':'at observation time; actual USGS delivery latency unavailable',
                'spatial_field':'uniform single-station temporal forcing, not flood hydrodynamics',
                'records_sha256':self.records_sha256}

@dataclass
class ReplayWorld(World):
    replay: GaugeReplay | None = None

    def truth(self,x,y,t):
        if self.replay is None: raise ReplayUnavailable('ReplayWorld has no attached series')
        return self.replay.normalized_value(t)

    def measurement_available(self,x,y,t):
        try: self.truth(x,y,t)
        except ReplayUnavailable: return False
        return True

    def measurement_metadata(self,x,y,t):
        if self.replay is None: raise ReplayUnavailable('ReplayWorld has no attached series')
        return self.replay.metadata(t)

    @classmethod
    def from_world(cls,world,replay):
        import copy
        result=cls.__new__(cls)
        result.__dict__.update(copy.deepcopy(vars(world)))
        result.replay=replay
        if abs(result.horizon-replay.simulation_horizon)>1e-9:
            raise ValueError('world/replay horizons differ')
        return result

def _epoch(value):
    result=datetime.fromisoformat(value.replace('Z','+00:00'))
    if result.tzinfo is None: raise ValueError('USGS time must include UTC offset')
    return result.timestamp()

def load_replay(project, event_id, *, simulation_horizon=180., frozen_protocol_path=None):
    """Load development data, or explicitly release held-out data after freeze.

    A held-out loader requires a FROZEN protocol referencing the exact dataset
    manifest hash. It never normalizes from test statistics or selects by outcomes.
    """
    project=Path(project)
    manifest_path=project/'data/manifests/usgs_data_manifest.json'
    raw_manifest=manifest_path.read_bytes();manifest_sha=hashlib.sha256(raw_manifest).hexdigest()
    manifest=json.loads(raw_manifest)
    if manifest.get('status')!='frozen_event_split_data_acquired_coverage_only':
        raise ValueError('data acquisition/coverage lock is incomplete')
    events=[row for row in manifest['events'] if row['id']==event_id]
    if len(events)!=1: raise ValueError('unknown/duplicate replay event')
    event=events[0]
    if event['split']!='development':
        if frozen_protocol_path is None: raise PermissionError('held-out replay requires a frozen protocol')
        protocol=json.loads(Path(frozen_protocol_path).read_text())
        if str(protocol.get('status','')).upper()!='FROZEN' or protocol.get('usgs_data_manifest_sha256')!=manifest_sha:
            raise PermissionError('protocol must freeze this exact USGS dataset manifest')
    selection_path=project/manifest['selection_path']
    if hashlib.sha256(selection_path.read_bytes()).hexdigest()!=manifest['selection_sha256']:
        raise ValueError('USGS split selection changed after acquisition')
    selection=json.loads(selection_path.read_text())
    parameter=event['replay_parameter']
    if parameter is None: raise ReplayUnavailable('preselected event has insufficient observation coverage')
    selected=event['selected_series'][parameter]
    items=[row for row in event['series'] if row['time_series_id']==selected and row['parameter_code']==parameter]
    if len(items)!=1: raise ValueError('replay series selection is ambiguous')
    series=items[0];path=project/series['path'];encoded=path.read_bytes()
    if hashlib.sha256(encoded).hexdigest()!=series['sha256']: raise ValueError('USGS record checksum mismatch')
    raw=gzip.decompress(encoded)
    if hashlib.sha256(raw).hexdigest()!=series['decoded_sha256']: raise ValueError('decoded USGS checksum mismatch')
    records=[]
    for line in raw.decode().splitlines():
        row=json.loads(line)
        if row['station_id']!=event['monitoring_location_id'] or row['parameter_code']!=parameter:
            raise ValueError('observation provenance differs from selected series')
        records.append(GaugeRecord(row['observation_id'],_epoch(row['time']),row['time'],row['value'],
            row['unit'],row['approval_status'],row['qualifier'],row['last_modified']))
    return GaugeReplay(event_id,event['split'],event['monitoring_location_id'],parameter,tuple(records),
        _epoch(event['start']+'T00:00:00Z'),_epoch(event['end']+'T00:00:00Z'),simulation_horizon,
        selection['coverage_policy']['maximum_replay_hold_seconds'],
        selection['normalization']['scale_by_parameter'][parameter],manifest_sha,series['sha256'])

# Explicit allowlisted codec registration; no dynamic import from snapshot data.
from .snapshot import register_snapshot_type
register_snapshot_type('GaugeRecord',GaugeRecord)
register_snapshot_type('GaugeReplay',GaugeReplay)
register_snapshot_type('ReplayWorld',ReplayWorld)
