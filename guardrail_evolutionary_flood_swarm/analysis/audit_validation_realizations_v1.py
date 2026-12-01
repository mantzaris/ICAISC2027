#!/usr/bin/env python3
"""Independent derivation/base-field audit, without running a policy."""
import argparse, hashlib, json, subprocess, sys
from dataclasses import asdict
from pathlib import Path
if not __debug__:
    raise RuntimeError('Independent audit requires assertions enabled; optimized Python is refused')
ROOT=Path(__file__).resolve().parents[1]
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path):return json.loads(Path(path).read_text())
def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)
def digest(value):return hashlib.sha256(canonical(value).encode()).hexdigest()
def audit():
    folder=ROOT/'data/manifests/validation_realizations_v1'
    design=read(folder/'design.json');source=read(folder/'design_source.json');registry=read(folder/'registry.json');decl_audit=read(folder/'registry_audit.json')
    bank_path=Path(design['common_bank']['path']);bank=read(bank_path);bank_sha=sha(bank_path)
    assert bank_sha=='90ea6471343c65f029aae9bd068959a00a353480dc0fcdf20d01c183277c928a'
    assert design['common_bank']['sha256']==bank_sha and sha(folder/'design_source.json')==design['construction_source']['sha256']
    assert registry['design_sha256']==digest(design) and registry['construction_source']==design['construction_source']
    repo=Path(subprocess.check_output(['git','rev-parse','--show-toplevel'],cwd=ROOT,text=True).strip())
    captured=ROOT/'work/validation_realizations_v1/construction_source/gprme'
    assert set(source['files'])=={p.name for p in captured.glob('*.py')}==set(source['source_sha256'])
    for name,item in source['files'].items():
        p=Path(item['path']);assert p.resolve()==(captured/name).resolve()
        data=subprocess.check_output(['git','show',source['source_commit']+':'+str((ROOT/'src/gprme'/name).relative_to(repo))],cwd=repo)
        assert sha(p)==source['source_sha256'][name]==item['sha256']==hashlib.sha256(data).hexdigest()
    for name in ('design.json','design_source.json'):
        data=subprocess.check_output(['git','show','a3ad017:'+str((folder/name).relative_to(repo))],cwd=repo)
        assert data==(folder/name).read_bytes()
    launcher=Path(source['launcher']['path']);assert sha(launcher)==source['launcher']['sha256']
    assert hashlib.sha256(subprocess.check_output(['git','show',source['source_commit']+':'+str(launcher.relative_to(repo))],cwd=repo)).hexdigest()==sha(launcher)
    # Only the verified historical base generator is imported. No production
    # realization builder or derive_seed function is imported or invoked.
    sys.path.insert(0,str(captured.parent))
    from gprme.banks import ScenarioBank
    import gprme.banks as loaded
    assert Path(loaded.__file__).resolve()==(captured/'banks.py').resolve()
    base_bank=ScenarioBank(bank_path);records=bank['suites']['VALIDATION']
    assert len(records)==12 and design['block_order']==[r['id'] for r in records]==list(registry['blocks'])
    excluded={r['seed'] for rows in bank['suites'].values() for r in rows};seeds=set();hashes=set();pairs=[]
    for record in records:
        name=record['id'];block=registry['blocks'][name];base=json.loads(canonical(asdict(base_bank.world(name))))
        assert block['bank_record']==record and block['base_world']==base
        assert block['block_sha256']==digest({'bank_record':record,'base_world':base})
        assert set(block['realizations'])=={'0','1'}
        for n in (0,1):
            derivation={'domain':'gprme.validation.environment.v1','bank_sha256':bank_sha,'block_id':name,'realization':n}
            h=hashlib.sha256(canonical(derivation).encode()).digest();seed=int.from_bytes(h[:8],'big')&((1<<63)-1)
            row=block['realizations'][str(n)];expected=json.loads(canonical(base));expected['seed']=seed
            assert row=={'derivation':derivation,'derivation_sha256':h.hex(),'world_seed':seed,'world':expected,'scenario_sha256':digest(expected)}
            assert seed not in excluded and seed not in seeds and row['scenario_sha256'] not in hashes
            seeds.add(seed);hashes.add(row['scenario_sha256'])
        pairs.append({'block':name,'base_world_sha256':digest(base),'world_seeds':[block['realizations'][str(n)]['world_seed'] for n in (0,1)]})
    assert decl_audit['registry_sha256']==digest(registry) and decl_audit['registry_file']['sha256']==sha(folder/'registry.json')
    assert registry['actual_model_requests']==registry['policy_episodes']==0 and registry['outcomes_accessed'] is False
    for file,needle in [('engine.py',"keyed_rng(self.world.seed,'sensor',sid,opportunity)"),('network.py',"keyed_rng(self.world.seed,'packet',sender,p.receiver,round(now,6),p.index)")]:
        assert needle in (captured/file).read_text(), 'stochastic-key source requires renewed inspection'
    return {'schema':1,'status':'passed_independent_derivation_and_fixed_base_audit','analysis_sha256':sha(__file__),
      'input_sha256':{str(p.relative_to(ROOT)):sha(p) for p in [folder/'design.json',folder/'design_source.json',folder/'registry.json',folder/'registry_audit.json',bank_path]},
      'source_commit':source['source_commit'],'verified_modules':len(source['files']),'paired_blocks':12,'distinct_environmental_keys':len(seeds),'pairs':pairs,
      'actual_model_requests':0,'policy_episodes':0,'validation_performance_accessed':False,'confirmatory_freeze_authorized':False,
      'scope':['Independent SHA256 seed arithmetic, collision checks, unchanged base fields and captured-source/Git joins.',
        'Base-world reconstruction uses the checksum-verified historical ScenarioBank generator; it is not an independent physical simulator.',
        'Distinct pseudo-random keys are not independent layouts; all methods will share the two registered environments per fixed block.',
        'No finalist selection, performance inference, empirical power or source/runtime safety guarantee is supplied.']}
def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();result=audit()
    with a.output.open('x') as f:json.dump(result,f,indent=2,sort_keys=True);f.write('\n')
    print(json.dumps({k:result[k] for k in ('status','verified_modules','paired_blocks','distinct_environmental_keys','actual_model_requests')}))
if __name__=='__main__':main()
