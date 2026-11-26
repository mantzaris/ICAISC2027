"""Same frozen generative backbone, with a calibrated real-record prompt adapter."""
import hashlib
import json
import time
from pathlib import Path

import torch

from src.memory import SCHEMA, prompt_messages
from src.model import AGE_BINS, GenerativeModel


def real_messages(episode, calibration):
    original = prompt_messages(episode)
    rates = [{k: r[k] for k in ('source', 'state', 'smoothed_rate')} for r in calibration['conditional_counts']]
    system = """You are a generative scientific collection agent for real environmental monitoring.
Infer CURRENT room occupancy: state 0 means empty, state 1 means at least one person.
Only the listed sensor reports have been received. The occupancy label is never given.
Reports are binary encodings of real measurements: A is motion detected by either PIR;
B is CO2 above 500 ppm; C is maximum light above 100 lux; D is maximum sound above 0.1 volts.
These reports are NOT occupancy labels. In particular, motion/sound may be absent in an occupied room.
The early calibration day's conditional report-one frequencies are supplied below. They may shift.
Sensors share a room and may be correlated; D is a costly sound measurement, not an oracle or guaranteed independent check.
A and D are available every record, B every two, C every four. A-C arrive one epoch later, D two.
One epoch is one recorded sample, approximately 30 seconds. Costs and availability are benchmark choices.
Use acquisition timestamps. Old readings may disagree after a real occupancy change.
Forecasts are previous predictions, not measurements. Missing reports are absent outcomes.
Infer state_one_percent, an integer 0..100. Also give fourteen nonnegative integer explanation weights 0..100:
[Z0_nominal,Z0_world_change,Z0_fault_A,Z0_fault_B,Z0_fault_C,Z0_fault_D,Z0_unresolved,
 Z1_nominal,Z1_world_change,Z1_fault_A,Z1_fault_B,Z1_fault_C,Z1_fault_D,Z1_unresolved].
Each seven-entry row is normalized independently. Nominal means unchanged occupancy and ordinary reports.
World_change means changed occupancy. Fault_s means that encoded source has become biased or unreliable.
Unresolved covers explanations outside these alternatives. Neither a change nor a fault is guaranteed.
Return only JSON with keys state_one_percent, weights, revision (under 120 characters), evidence (at most three received IDs).
Do not invent observations or use unseen labels. Before observations, both occupancy states are equally possible.
Calibration conditional report-one rates: """ + json.dumps(rates, separators=(',', ':'))
    return [{'role': 'system', 'content': system}, original[1]]


class FollowupModel(GenerativeModel):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.calibration = json.loads((self.root/'followup/data/calibration.json').read_text())
        super().build_likelihood_table('numeric')
        self.synthetic_table, self.synthetic_manifest = self.table, self.table_manifest
        self.real_table, self.real_manifest = None, None

    def messages(self, episode):
        return real_messages(episode, self.calibration) if getattr(episode.world, 'kind', '') == 'real' else prompt_messages(episode)

    def generate_beliefs(self, episodes, decode_offset=0):
        prompts = [self.chat(self.messages(e)) for e in episodes]
        params = [self.SamplingParams(temperature=.7, top_p=.8, top_k=20, max_tokens=self.max_tokens,
                  seed=(e.world.seed*1009 + e.epoch*9176 + decode_offset) % (2**31-1),
                  guided_decoding=self.GuidedDecodingParams(json=SCHEMA)) for e in episodes]
        start_unix, start = time.time(), time.monotonic()
        outputs = self.engine.generate(prompts, params, use_tqdm=False)
        elapsed = time.monotonic()-start
        return [{'text': o.outputs[0].text, 'finish_reason': o.outputs[0].finish_reason,
                 'prompt_tokens': len(o.prompt_token_ids), 'output_tokens': len(o.outputs[0].token_ids),
                 'prompt_sha256': hashlib.sha256(p.encode()).hexdigest(), 'batch_seconds': elapsed,
                 'batch_start_unix': start_unix, 'batch_size': len(episodes)} for p, o in zip(prompts, outputs)]

    def real_likelihood_messages(self, source, state, cause, age):
        rates = {r['state']: r['smoothed_rate'] for r in self.calibration['conditional_counts'] if r['source'] == source}
        descriptions = {
            'nominal': f'Occupancy has been {state} throughout; encoded sources are ordinary.',
            'world_change': f'Occupancy changed from {1-state} to {state} at an unknown time within the last 8 epochs. Sources are ordinary.',
            'unresolved': f'Occupancy is {state}, but encoded source behavior may be outside the described models.'}
        for s in 'ABCD':
            descriptions['fault_'+s] = f'Occupancy stayed {state}. Encoded source {s} began reversing its binary reports at an unknown time within the last 8 epochs. Other sources are ordinary.'
        return [{'role': 'system', 'content':
                 'You generate counterfactual binary sensor-report probabilities. State 0 is an empty room, state 1 occupied. '
                 f'For ordinary source {source}, early calibration gives P(report=1|state=0)={rates[0]:.6f}, '
                 f'P(report=1|state=1)={rates[1]:.6f}. These are report probabilities, not correctness rates. '
                 'There is no additional declared response lag beyond the sample timestamp. '
                 'Reversing a binary report changes its report-one probability to one minus that probability. '
                 'An old sample can precede an unknown change. Return only JSON with probability, a number from 0 to 1.'},
                {'role': 'user', 'content': f'{descriptions[cause]} Source {source}; sample acquired {age} epochs ago. What is P(REPORT=1)?'}]

    def build_real_table(self):
        causes = ('nominal', 'world_change', 'fault_A', 'fault_B', 'fault_C', 'fault_D', 'unresolved')
        specs = [(age, s, z, cause) for age in AGE_BINS for s in 'ABCD' for z in (0, 1) for cause in causes]
        messages = [self.real_likelihood_messages(s, z, cause, age) for age, s, z, cause in specs]
        prompts = [self.chat(m) for m in messages]
        digest = hashlib.sha256((json.dumps(self.manifest, sort_keys=True)+''.join(prompts)).encode()).hexdigest()
        path = self.root/'followup/data'/f'real_likelihood_{digest[:16]}.json'
        if path.exists():
            data = json.loads(path.read_text())
        else:
            schema = {'type': 'object', 'properties': {'probability': {'type': 'number', 'minimum': 0, 'maximum': 1}},
                      'required': ['probability'], 'additionalProperties': False}
            params = self.SamplingParams(temperature=0., max_tokens=32, seed=2718,
                        guided_decoding=self.GuidedDecodingParams(json=schema))
            outputs = self.engine.generate(prompts, params, use_tqdm=False)
            raw = []
            for spec, prompt, output in zip(specs, messages, outputs):
                p = float(json.loads(output.outputs[0].text)['probability'])
                if not 0 <= p <= 1: raise ValueError('Invalid real likelihood')
                raw.append({'condition': spec, 'messages': prompt, 'response': output.outputs[0].text, 'probability': p})
            data = {'sha256': digest, 'model': self.manifest, 'calibration': self.calibration,
                    'probabilities': [r['probability'] for r in raw], 'raw': raw}
            path.write_text(json.dumps(data, indent=2)+'\n')
        p = torch.tensor(data['probabilities'], device='cuda').reshape(len(AGE_BINS), 4, 2, 7).clamp(1e-6, 1-1e-6)
        self.real_table = torch.stack((1-p, p), -1)
        self.real_manifest = {'path': str(path.relative_to(self.root)), 'sha256': digest, 'mode': 'numeric_real'}

    def set_domain(self, domain):
        if domain == 'real':
            if self.real_table is None: self.build_real_table()
            self.table, self.table_manifest = self.real_table, self.real_manifest
        else:
            self.table, self.table_manifest = self.synthetic_table, self.synthetic_manifest
