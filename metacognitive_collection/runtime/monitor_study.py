"""Read-only progress heartbeat; never touches the GPU or experiment settings."""
import json
import time
from pathlib import Path

root=Path(__file__).resolve().parents[1]
while True:
    status=json.loads((root/'.runtime/pipeline_status.json').read_text())
    counts={p.name:len(list(p.glob('*/summary.json'))) for p in sorted((root/'runs').glob('eval_*'))}
    stage=status['stages'][-1]
    print(json.dumps({'utc':time.strftime('%H:%M:%S',time.gmtime()),'stage':stage['stage'],
                      'status':stage['status'],'complete_episodes':sum(counts.values()),'runs':counts}),flush=True)
    if stage['status']=='failed' or status.get('status')=='complete': break
    time.sleep(45)
