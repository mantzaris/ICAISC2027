#!/usr/bin/env python3
"""Measure lossless fixed-dictionary frames on untouched development validation records."""
import gzip,hashlib,json,time
from pathlib import Path
from gprme.compressed_evidence import CompressedDurableRecords
from gprme.dictionary_evidence import DictionaryDurableRecords,recover_dictionary
from gprme.evidence import encode
ROOT=Path(__file__).resolve().parents[1]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def lines(path):return [json.loads(line) for line in gzip.open(path,'rt')]
def main():
 declaration=ROOT/'configs/mappo_dictionary_storage_v1.json';cfg=json.loads(declaration.read_text());pilot=ROOT/cfg['pilot'];out=ROOT/'work/mappo_dictionary_storage_v1';out.mkdir(exist_ok=False)
 dictionaries=ROOT/'data/dictionaries/mappo_v1';dictionaries.mkdir(parents=True,exist_ok=False);reports=[];catalog={}
 for name in cfg['streams']:
  if name=='training_decisions':
   sample=ROOT/'work/mappo_storage_profile/derived_training_receipts.jsonl.gz';records=lines(sample);middle=len(records)//2;training,validation=records[:middle],records[middle:];train_path=validation_path=sample
  else:
   train_path=pilot/'segments/segment-0000/episode-00000'/(name+'.jsonl.gz');validation_path=pilot/'segments/segment-0001/episode-00001'/(name+'.jsonl.gz');training=lines(train_path);validation=lines(validation_path)
  dictionary=b''.join(encode(row).encode() for row in training)[-cfg['dictionary_max_bytes']:];dictionary_path=dictionaries/(name+'.bin');dictionary_path.write_bytes(dictionary)
  catalog[name]={'path':str(dictionary_path.relative_to(ROOT)),'sha256':sha(dictionary_path),'bytes':len(dictionary),'training_source_sha256':sha(train_path),'validation_source_sha256':sha(validation_path),'training_records':len(training),'validation_records':len(validation)}
  timings={}
  for mode in ['gzip_members','dictionary_frames']:
   path=out/(name+'.'+mode);cpu=time.process_time();wall=time.monotonic()
   writer=CompressedDurableRecords(path) if mode=='gzip_members' else DictionaryDurableRecords(path,dictionary)
   for record in validation:writer.append(record)
   writer.close();timings[mode]={'bytes':path.stat().st_size,'cpu_seconds':time.process_time()-cpu,'wall_seconds':time.monotonic()-wall,'path':str(path.relative_to(ROOT)),'sha256':sha(path)}
   if mode=='dictionary_frames':
    recovery=recover_dictionary(path,dictionary);assert recovery['records']==validation and recovery['truncated_tail_bytes']==0
  reports.append({'stream':name,'training_records':len(training),'validation_records':len(validation),**timings});print(name,timings['gzip_members']['bytes'],timings['dictionary_frames']['bytes'],flush=True)
 manifest={'format':'GPRZ1','compression_level':6,'config_sha256':sha(declaration),'dictionaries':catalog,'script_sha256':sha(__file__),'implementation_sha256':sha(ROOT/'src/gprme/dictionary_evidence.py'),'status':'fixed_dictionaries_built_and_lossless_validation_passed','algorithm_changes':False}
 (ROOT/'data/manifests/mappo_evidence_dictionaries_v1.json').write_text(json.dumps(manifest,indent=2)+'\n')
 report={'status':'executed_independent_development_storage_validation','declaration_sha256':sha(declaration),'dictionary_manifest_sha256':sha(ROOT/'data/manifests/mappo_evidence_dictionaries_v1.json'),'rows':reports,'model_calls':0,'gpu_work':False,'limits':['Dictionaries learned from episode0 and validated on episode1; receipt sample uses separate first/second halves.','All decoded JSON records exactly equal original validation records; no existing raw file is edited or removed.','Future compression and CPU rates depend on policy/event distributions; this is an empirical forecast basis, not a fixed guarantee.']}
 (ROOT/'data/manifests/mappo_dictionary_storage_v1.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
