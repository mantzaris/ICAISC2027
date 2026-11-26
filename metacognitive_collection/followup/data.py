"""Real-record provenance, chronological splits, and CUDA measurement encoding."""
import argparse
import hashlib
import json
from pathlib import Path

import pandas as pd
import torch

from src.simulator import World, require_cuda

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT/'followup/data'
ENCODING = {
    'A': {'columns': ['S6_PIR', 'S7_PIR'], 'reduction': 'maximum', 'threshold': .5, 'unit': 'binary motion'},
    'B': {'columns': ['S5_CO2'], 'reduction': 'maximum', 'threshold': 500., 'unit': 'ppm'},
    'C': {'columns': ['S1_Light', 'S2_Light', 'S3_Light', 'S4_Light'], 'reduction': 'maximum', 'threshold': 100., 'unit': 'lux'},
    'D': {'columns': ['S1_Sound', 'S2_Sound', 'S3_Sound', 'S4_Sound'], 'reduction': 'maximum', 'threshold': .1, 'unit': 'volts'},
}


class RealData:
    def __init__(self):
        self.frame = pd.read_csv(DATA/'Occupancy_Estimation.csv')
        self.times = pd.to_datetime(self.frame.Date+' '+self.frame.Time)
        if not self.times.is_monotonic_increasing: raise ValueError('Unexpected chronology')
        device = require_cuda()
        self.raw = torch.stack([torch.tensor(self.frame[v['columns']].values, dtype=torch.float32, device=device).max(1).values
                                for v in ENCODING.values()], 1)
        thresholds = torch.tensor([v['threshold'] for v in ENCODING.values()], device=device)
        self.encoded = (self.raw > thresholds).long()
        self.truth = (torch.tensor(self.frame.Room_Occupancy_Count.values, device=device) > 0).long()
        self.windows = self.make_windows()

    def make_windows(self):
        dates = list(dict.fromkeys(self.frame.Date))
        result = []
        # Only dates and timestamps determine eligibility; no labels select windows.
        for date in dates[1:]:
            indices = self.frame.index[self.frame.Date == date].tolist()
            chunks, chunk = [], []
            for i in indices:
                if chunk and (self.times.iloc[i]-self.times.iloc[chunk[-1]]).total_seconds() > 90:
                    chunks.append(chunk); chunk = []
                chunk.append(i)
            if chunk: chunks.append(chunk)
            for segment, chunk in enumerate(chunks):
                for j in range(0, len(chunk)-63, 64):
                    rows = chunk[j:j+64]
                    result.append({'window_id': len(result), 'split': 'development' if date == dates[1] else 'test',
                                   'date': date, 'segment': segment, 'start_row': rows[0], 'stop_row': rows[-1]+1,
                                   'block': f'{date}:{segment}:{j//256}',
                                   'first_timestamp': str(self.times.iloc[rows[0]]),
                                   'last_timestamp': str(self.times.iloc[rows[-1]])})
        return result


def prepare():
    data = RealData()
    date = data.frame.Date.iloc[0]
    mask = torch.tensor((data.frame.Date == date).values, device='cuda')
    records = []
    for s, source in enumerate('ABCD'):
        for z in (0, 1):
            selected = mask & (data.truth == z)
            n = selected.sum()
            if n.item() == 0: raise ValueError('Calibration prefix lacks a state')
            ones = data.encoded[selected, s].sum()
            records.append({'source': source, 'state': z, 'n': int(n.item()), 'ones': int(ones.item()),
                            'smoothed_rate': ((ones+1)/(n+2)).item()})
    record = {'calibration_date': date, 'calibration_rows': int(mask.sum().item()),
              'encoding': ENCODING, 'conditional_counts': records,
              'rule': 'Fixed physical thresholds declared before viewing conditional counts; no fitted classifier.',
              'target': 'Room_Occupancy_Count > 0', 'statistical_device': 'CUDA'}
    (DATA/'calibration.json').write_text(json.dumps(record, indent=2)+'\n')
    split = {'dataset_sha256': hashlib.sha256((DATA/'Occupancy_Estimation.csv').read_bytes()).hexdigest(),
             'calibration_date': date, 'development_date': list(dict.fromkeys(data.frame.Date))[1],
             'test_dates': list(dict.fromkeys(data.frame.Date))[2:], 'windows': data.windows,
             'note': 'The repository description says four collection days, but the supplied CSV has seven distinct dates. Splits use actual timestamps.'}
    (DATA/'split_manifest.json').write_text(json.dumps(split, indent=2)+'\n')
    print(json.dumps({'calibration': record, 'window_counts': {s: sum(w['split'] == s for w in data.windows) for s in ('development', 'test')}}, indent=2))


class RealWorld(World):
    def __init__(self, window, mode, config, data):
        seed = 1700000 + window['window_id']
        super().__init__(seed, 'stable', config)
        injected_onset = self.onset
        self.kind = 'real'
        self.response_lag = 0
        self.window = window
        self.regime = mode
        self.onset = 16 if mode == 'real_native' else injected_onset
        self.periods = (1, 2, 4, 1)
        start, stop = window['start_row'], window['stop_row']
        state = data.truth[start:stop].clone()
        values = data.encoded[start:stop].clone()
        if mode != 'real_native':
            g = torch.Generator(device='cuda').manual_seed(seed+49157)
            flip = torch.rand((64, 4), generator=g, device='cuda')
            age = torch.arange(64, device='cuda')-self.onset
            severity = (age.clamp_min(0)/12).clamp_max(1)*.85 if mode == 'real_drift' else (age >= 0)*.9
            values[:, self.fault_source] ^= (flip[:, self.fault_source] < severity).long()
        self.state = torch.cat((state, state[-1:]))
        self.values = torch.cat((values, values[-1:]))
        self.raw = data.raw[start:stop].clone()
        self.exposure = torch.zeros(65, device='cuda', dtype=torch.long)

    def evaluator(self, epoch):
        return {'true_state': int(self.state[epoch].item()), 'event_epoch': self.onset,
                'fault_source': self.fault_source if self.regime != 'real_native' else None,
                'exposure': 0, 'window_id': self.window['window_id'], 'recording_date': self.window['date'],
                'raw_row': self.window['start_row']+epoch, 'domain': self.regime}


if __name__ == '__main__':
    prepare()
