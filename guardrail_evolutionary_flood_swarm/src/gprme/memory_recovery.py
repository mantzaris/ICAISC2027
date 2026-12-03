"""Outcome-blind, whole-block recovery of the registered memory study."""
from copy import deepcopy
from .aggregate import checked,sha
from .jobs import JobSpec
from .schema import digest
from .memory_study import require

def validate_recovery(config,matrix):
 r=config['recovery'];require(r['status']=='prospectively_frozen_before_any_score_readout','unregistered recovery')
 old=checked(r['original_configuration']);rows=checked(r['original_matrix'])['rows'];freeze=checked(r['original_freeze']);audit=checked(r['interruption_audit'])
 require(r['retained_prefix_rows']==64 and r['repeated_block']==16 and audit['closed_episodes']==67 and not audit['task_outcomes_inspected'],'recovery rule changed')
 require(config['policy']==old['policy'] and config['world_registry']==old['world_registry'] and config['worker_contract']['execution']==old['worker_contract']['execution'],'policy, world or serving changed')
 require(len(matrix['rows'])==72 and len(rows)==72,'recovery denominator changed')
 for i,(a,b) in enumerate(zip(matrix['rows'],rows)):
  expected=deepcopy(b)
  if i>=64:expected['job']['source_commit']=config['source_commit']
  require(a==expected,'registered world/arm/order/seed changed')
 require(r['original_protocol_hash']==freeze['protocol_hash'],'original freeze binding changed')
 require(config['diagnostic_fixtures']==old['diagnostic_fixtures'],'synthetic fixtures changed')
 for name,value in old['worker_contract']['source_sha256'].items():
  if name!='engine.py':require(config['worker_contract']['source_sha256'][name]==value,'unrelated runtime source changed: '+name)
 require(set(config['worker_contract']['source_sha256'])-set(old['worker_contract']['source_sha256'])=={'memory_recovery.py'},'unexpected new runtime module')
 require(len(r['retained_jobs'])==64 and len(r['superseded_results'])==3,'retained/superseded counts changed')
 return r

def bound_spec(row,config,freeze):
 h=config['recovery']['original_protocol_hash'] if row['block_index']<16 else freeze['protocol_hash']
 return JobSpec(**dict(row['job'],protocol_hash=h))

def validate_retained_job(row,config,freeze,jobdir):
 from pathlib import Path
 import json
 r=config['recovery'];spec=bound_spec(row,config,freeze);binding=r['retained_jobs'][spec.key]
 require(digest(row)==binding['row_sha256'],'retained row changed')
 require(sha(Path(jobdir)/'result.json')==binding['result']['sha256'],'copied retained result changed')
 require(json.loads((Path(jobdir)/'spec.json').read_text())==dict(row['job'],protocol_hash=r['original_protocol_hash']),'retained spec changed')
 checked(binding['result']);return spec
