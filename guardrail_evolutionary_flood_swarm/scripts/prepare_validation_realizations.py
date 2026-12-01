#!/usr/bin/env python3
"""CPU-only source declaration and deterministic nested environment construction."""
import argparse,hashlib,json,os,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from gprme.aggregate import read,reference,sha,checked
from gprme.fixed_llm_tuning import write_new
from gprme.validation_realizations import build_registry,audit_registry,RULE,DOMAIN
from gprme.source_bundle import capture_source


def main():
    p=argparse.ArgumentParser();p.add_argument('--stage',choices=('declare','construct'),required=True);p.add_argument('--declaration',type=Path,required=True)
    p.add_argument('--source-directory',type=Path);p.add_argument('--output',type=Path);a=p.parse_args();os.chdir(ROOT)
    if a.stage=='declare':
        if a.source_directory is None:raise ValueError('explicit empty immutable source directory required')
        copied=capture_source(ROOT,a.source_directory);files={name:reference(a.source_directory/'gprme'/name) for name in copied}
        source=a.declaration.with_name(a.declaration.stem+'_source.json')
        write_new(source,{'evidence_class':'source_inventory_before_world_construction','source_sha256':copied,'files':files,
            'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),'launcher':reference(__file__)})
        bank=reference(ROOT/'configs/development_banks.json');document=checked(bank)
        write_new(a.declaration,{'schema':'gprme.validation_environment_design.v1','status':'reviewed_before_validation_outcomes',
            'common_bank':bank,'rule':RULE,'domain':DOMAIN,'realization_ids':[0,1],'construction_source':reference(source),
            'block_order':[r['id'] for r in document['suites']['VALIDATION']],
            'policy_dispatch_authorized':False,'coordinator_review':'docs/validation_realization_design_v1.md',
            'seed_rule':'SHA256 canonical derivation object; first8bytes unsigned big-endian AND (2**63-1); abort every collision; no retry/salt'})
        print(json.dumps({'status':'declared_no_world_construction','declaration':reference(a.declaration),'next':'commit and review this exact declaration before --stage construct'}));return
    declaration=read(a.declaration)
    # The reviewed source-bound declaration must be committed before construction.
    repo=Path(subprocess.check_output(['git','rev-parse','--show-toplevel'],text=True).strip())
    relative=a.declaration.resolve().relative_to(repo)
    committed=subprocess.check_output(['git','show','HEAD:'+str(relative)])
    if committed!=a.declaration.read_bytes():raise ValueError('commit exact declaration before constructing worlds')
    if a.output is None:raise ValueError('explicit new output path required')
    source=checked(declaration['construction_source'])
    if source['launcher']!=reference(__file__):raise ValueError('construction launcher differs from reviewed inventory')
    for path in [Path(__file__).resolve()]+[ROOT/'src/gprme'/name for name in source['source_sha256']]:
        committed=subprocess.check_output(['git','show','HEAD:'+str(path.relative_to(repo))])
        if hashlib.sha256(committed).hexdigest()!=sha(path):raise ValueError('commit exact construction source before constructing worlds')
    registry=build_registry(declaration);write_new(a.output,registry)
    audit=audit_registry(declaration,registry);audit['registry_file']=reference(a.output);audit['declaration']=reference(a.declaration)
    write_new(a.output.with_name(a.output.stem+'_audit.json'),audit);print(json.dumps(audit,indent=2))
if __name__=='__main__':main()
