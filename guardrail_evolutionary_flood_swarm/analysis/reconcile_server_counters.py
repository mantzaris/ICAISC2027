#!/usr/bin/env python3
"""Reconcile retained counters from both ready vLLM launches with audited rows."""
import csv
import hashlib
import json
from pathlib import Path
import re

PROJECT=Path(__file__).resolve().parents[1]

def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def main():
    analysis=PROJECT/'data/manifests/local_pilot_analysis.json'
    summary=json.loads(analysis.read_text())
    panel=summary['panel_data']['requests']; rows_path=Path(panel['path'])
    assert sha(rows_path)==panel['sha256']
    with rows_path.open() as stream: rows=list(csv.DictReader(stream))
    assert len({(r['run_id'],r['request_id']) for r in rows})==len(rows)
    assert all(r['server_request']=='True' and r['status']=='completed' and r['usage_known']=='True' for r in rows)
    expected={'requests':len(rows),'prompt_tokens':sum(int(r['prompt_tokens']) for r in rows),
              'completion_tokens':sum(int(r['completion_tokens']) for r in rows),
              'truncated':sum(r['truncated']=='True' for r in rows)}
    snapshots=[]
    for name in ['metrics-after-attempt2.txt','metrics-final.txt']:
        path=PROJECT/'work/local_gpu_setup'/name; content=path.read_text()
        def values(metric):
            matches=re.findall(r'^vllm:'+metric+r'\{([^\n]+)\}\s+([0-9.eE+-]+)$',content,re.M)
            assert matches and all('model_name="Qwen/Qwen3-8B"' in labels and 'engine="0"' in labels for labels,_ in matches)
            assert all(float(v).is_integer() and float(v)>=0 for _,v in matches)
            return [(labels,int(float(value))) for labels,value in matches]
        completed=values('request_success_total')
        prompts=values('request_prompt_tokens_sum'); outputs=values('request_generation_tokens_sum')
        assert len(prompts)==len(outputs)==1
        assert {re.search(r'finished_reason="([^"]+)"',k).group(1) for k,_ in completed}=={'stop','length','abort'}
        assert sum(v for k,v in completed if 'finished_reason="abort"' in k)==0
        snapshots.append({'path':str(path.relative_to(PROJECT)),'sha256':sha(path),
            'requests':sum(v for _,v in completed),'prompt_tokens':prompts[0][1],
            'completion_tokens':outputs[0][1],
            'truncated':sum(v for k,v in completed if 'finished_reason="length"' in k)})
    measured={key:sum(s[key] for s in snapshots) for key in expected}
    assert measured==expected, (measured,expected)
    result={'status':'all_server_counters_reconciled','confirmatory':False,'totals':measured,
            'server_snapshots':snapshots,'analysis_sha256':sha(analysis),'panel':panel,
            'analysis_source_sha256':sha(__file__),
            'scope':'Counters for both ready local server launches match audited requests/tokens/truncations. This does not add unmetered setup/idle GPU time or whole-system energy.'}
    (PROJECT/'data/manifests/server_counter_reconciliation.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps(result['totals']))

if __name__=='__main__': main()
