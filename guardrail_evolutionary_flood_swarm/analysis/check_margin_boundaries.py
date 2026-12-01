#!/usr/bin/env python3
"""Scoped deterministic numerical-boundary regression; no new random datasets."""
import argparse,hashlib,importlib.util,json,math,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
from gprme.statistics import MARGIN_TIE_ATOL,margin_decision
spec=importlib.util.spec_from_file_location('calibration',ROOT/'analysis/calibrate_crossed_bootstrap.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    source={name:sha(ROOT/name) for name in ('src/gprme/statistics.py','src/gprme/search.py','analysis/calibrate_crossed_bootstrap.py','analysis/check_margin_boundaries.py','tests/test_statistics.py')}
    original_path=ROOT/'data/manifests/bootstrap_synthetic_calibration_v1.json'
    original=json.loads(original_path.read_text());raw=ROOT/original['raw_result']['path']
    assert sha(raw)==original['raw_result']['sha256']
    receipt={'schema':1,'status':'running','scope':'prospective arithmetic-tie correction only; original random calibration unchanged',
      'original_calibration':{'path':str(original_path.relative_to(ROOT)),'sha256':sha(original_path)},'source_sha256':source,
      'margin_tie_atol':MARGIN_TIE_ATOL,'tolerance_basis':'8 * math.ulp(1.0); binary64 fraction-effect arithmetic equality convention',
      'margins':original['margins'],'bootstrap':original['bootstrap'],'new_random_datasets':0,'actual_model_requests':0,
      'held_out_outcomes_accessed':False,'checks':[],'failures':[],'registered_estimator_qualification':'unqualified_for_confirmatory_freeze',
      'qualification_reason':'finite-five-policy synthetic coverage failures remain; empirical power is not established',
      'interval_method_changed':False,'registered_margins_changed':False,'empirical_power_gate_satisfied':False}
    start=time.monotonic()
    for old in original['deterministic_boundary_checks']:
        margin=old['margin']
        for offset,expected in [(0.,'inconclusive'),(1e-12,'supported'),(-1e-12,'target_ruled_out')]:
            a=module.np.full((60,5,2),.5+margin+offset);b=module.np.full((60,1,2),.5)
            effect=module.production_result(a,b,10000,7719);decision=margin_decision(effect,margin)
            row={'margin':margin,'score_offset':offset,'expected':expected,'observed':decision,'ci95':effect['ci95'],'passed':decision==expected}
            if offset==0.:
                row['original_ci95']=old['production']['ci95'];row['interval_bitwise_unchanged']=effect['ci95']==old['production']['ci95']
                row['original_classification']=old['decision'];row['passed']&=row['interval_bitwise_unchanged']
            receipt['checks'].append(row)
            if not row['passed']:receipt['failures'].append(row)
    receipt['status']='passed_scoped_arithmetic_regression' if not receipt['failures'] else 'failed_scoped_arithmetic_regression'
    receipt['elapsed_wall_seconds']=time.monotonic()-start
    receipt['source_hashes_unchanged']=all(sha(ROOT/name)==value for name,value in source.items())
    module.write_new(args.output,receipt)
    print(json.dumps({'status':receipt['status'],'checks':len(receipt['checks']),'failures':len(receipt['failures'])}))
    if receipt['failures']:raise SystemExit(1)
if __name__=='__main__':main()
