"""Independently recompute reference completion from retained raw event records."""
from pathlib import Path
import gzip
import hashlib
import json
import math
import subprocess
from gprme.world import development_world

project=Path('guardrail_evolutionary_flood_swarm')
path=project/'data/manifests/reference_checks.json'
report=json.loads(path.read_text())
runtime_names=['__init__.py','cli.py','controllers.py','engine.py','ledger.py','network.py','schema.py','serving.py','world.py']
checks=[]
for row in report['rows']:
    raw=Path(row['path'])
    manifest=json.loads((raw/'manifest.json').read_text())
    # Find a retained source commit matching the actual runtime hashes. The
    # first batch's dirty source was subsequently committed as 5ad8abf.
    candidates=list(dict.fromkeys([manifest.get('source_commit'),
        subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),'5ad8abf']))
    matched_commit=None
    for candidate in filter(None,candidates):
        matches=True
        for name in runtime_names:
            try: content=subprocess.check_output(['git','show',f'{candidate}:guardrail_evolutionary_flood_swarm/src/gprme/{name}'],stderr=subprocess.DEVNULL)
            except subprocess.CalledProcessError:
                matches=False; break
            if hashlib.sha256(content).hexdigest()!=manifest['source_file_sha256'][name]:
                matches=False; break
        if matches:
            matched_commit=candidate; break
    assert matched_commit is not None, 'No retained commit matches runtime source'
    assert hashlib.sha256((project/'src/gprme/world.py').read_bytes()).hexdigest()==manifest['source_file_sha256']['world.py'], 'Use the recorded world generator for this audit'
    with gzip.open(raw/'events.jsonl.gz','rt') as stream: events=[json.loads(line) for line in stream]
    world=development_world(row['seed'],row['bodies'],row['regime'])
    tasks={t.id:t for t in world.tasks}
    observations={e['id']:e for e in events if e['kind']=='observation'}
    successes=[e for e in events if e['kind']=='valid_task']
    assert len(successes)==len({e['task'] for e in successes})
    for event in successes:
        task=tasks[event['task']]; now=event['time']
        assert task.release<=now<=task.deadline+1e-9
        assert event['gateway']==task.gateway
        evidence=[observations[i] for i in event['observations']]
        assert len({o['sensor'] for o in evidence})>=task.sources
        for o in evidence:
            assert task.release<=o['acquired']<=now
            assert now-o['acquired']<=task.max_age+1e-9
            assert math.dist((o['x'],o['y']),(task.x,task.y))<=2
            assert abs(o['value']-world.truth(o['x'],o['y'],o['acquired']))<=.06
    numerator=sum(tasks[e['task']].weight for e in successes)
    denominator=sum(t.weight for t in tasks.values())
    assert numerator==row['weighted_numerator'] and denominator==row['weighted_denominator']
    assert len(successes)==row['valid_tasks'] and abs(numerator/denominator-row['completion'])<1e-12
    assert row['physics_steps']==1800 and row['model_requests']==0
    assert hashlib.sha256((raw/'metrics.json').read_bytes()).hexdigest()==row['metrics_sha256']
    checks.append({'path':str(raw),'valid_tasks':len(successes),'numerator':numerator,'denominator':denominator,
                   'manifest_sha256':hashlib.sha256((raw/'manifest.json').read_bytes()).hexdigest(),
                   'runtime_matches_commit':matched_commit,'matched_runtime_files':runtime_names})
result={'status':'passed','episodes':len(checks),'scope':'raw task/evidence arithmetic and runtime source provenance; no independent transport-path reconstruction',
        'source_report_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'checks':checks}
(project/'data/manifests/reference_evidence_audit.json').write_text(json.dumps(result,indent=2)+'\n')
print('Verified raw completion arithmetic and source provenance for',len(checks),'development episodes')
