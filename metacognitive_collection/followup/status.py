"""Read-only progress summary; does not expose incomplete outcome estimates."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def main():
    protocol=json.loads((ROOT/'followup/protocol.json').read_text())
    status=json.loads((ROOT/'followup/results/pipeline_status.json').read_text())
    counts={task['run_id']:len(list((ROOT/'followup/runs'/task['run_id']).glob('*/summary.json')))
            for task in protocol['schedule']}
    log=(ROOT/'.runtime/followup_evaluation_pipeline.log').read_text(errors='replace').splitlines()
    events=[]
    for line in log:
        if line.startswith('{'):
            try: events.append(json.loads(line))
            except json.JSONDecodeError: pass
    progress=next((row for row in reversed(events) if row.get('event')=='progress'),{})
    replay=next((row for row in reversed(events) if 'replayed' in row),{})
    result={'stage':status['active_step'],'status':status['status'],
            'episodes_complete':sum(counts.values()),'episodes_planned':protocol['expected']['episodes'],
            'counts':counts,'latest_rollout_progress':progress,
            'replayed_episodes':replay.get('episodes',0)}
    if status['status']=='failed': result['error_tail']=log[-12:]
    print(json.dumps(result,indent=2))


if __name__=='__main__': main()
