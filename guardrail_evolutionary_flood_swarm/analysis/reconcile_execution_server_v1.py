#!/usr/bin/env python3
"""Reconcile the closed revision's calls and tokens with its owned vLLM server."""
import argparse
import hashlib
import json
from pathlib import Path
import re


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def ref(path):
    return {'path':str(Path(path).resolve()),'sha256':sha(path)}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--results',required=True,type=Path)
    p.add_argument('--metrics',required=True,type=Path)
    p.add_argument('--out',required=True,type=Path)
    a=p.parse_args()
    assert not a.out.exists()
    result=json.loads(a.results.read_text())
    assert result['status']=='all_declared_rows_independently_audited' and result['stage']=='evaluation'
    cfg=json.loads((a.results.resolve().parents[2]/'configuration.json').read_text())
    stages=[(a.results,result)]
    for item in cfg.get('previous_pilots',[])+[cfg['pilot_results']]:
        path=Path(item['path']);assert sha(path)==item['sha256']
        value=json.loads(path.read_text());assert value['status']=='all_declared_rows_independently_audited'
        stages.append((path,value))
    assert len({sha(path) for path,_ in stages})==len(stages)
    expected={key:sum(value['physical_costs'][key] for _,value in stages) for key in ['requests','input_tokens','output_tokens']}
    text=a.metrics.read_text()
    def values(metric):
        matches=re.findall(r'^vllm:'+metric+r'\{([^\n]+)\}\s+([0-9.eE+-]+)$',text,re.M)
        assert matches and all('model_name="Qwen/Qwen3-8B"' in labels and 'engine="0"' in labels for labels,_ in matches)
        assert all(float(v).is_integer() and float(v)>=0 for _,v in matches)
        return [(labels,int(float(value))) for labels,value in matches]
    completed=values('request_success_total')
    assert sum(v for k,v in completed if 'finished_reason="abort"' in k)==0
    prompts=values('request_prompt_tokens_sum');outputs=values('request_generation_tokens_sum')
    assert len(prompts)==len(outputs)==1
    measured={'requests':sum(v for _,v in completed),'input_tokens':prompts[0][1],'output_tokens':outputs[0][1]}
    assert measured==expected,(measured,expected)
    assert sum(v for _,v in values('num_requests_running'))==0
    assert sum(v for _,v in values('num_requests_waiting'))==0
    receipt={'schema':'gprme.execution_server_counter_reconciliation.v1',
             'status':'all_revision_calls_and_tokens_match_owned_server',
             'totals':measured,'completed_by_reason':completed,
             'running_requests':0,'waiting_requests':0,
             'server_metrics':ref(a.metrics),'stage_results':[ref(path) for path,_ in stages],
             'verifier':ref(__file__),
             'scope':'The development pilot and complete execution-evidence evaluation on one owned server launch; no historical launches included.'}
    a.out.write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps({'status':receipt['status'],'totals':measured}))


if __name__=='__main__':
    main()
