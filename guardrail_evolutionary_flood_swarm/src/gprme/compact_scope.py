"""Strictly versioned compact study; never reclassifies the original experiment."""
from .aggregate import checked

PROTOCOL_SHA256='64027e7e55a66ecfbf86b0b2b3ae91717b82760540fed6f784bc295b03f5b946'
REVISION='compact_fixed_bins_v1'
EDGES={axis:[.5] for axis in ('rho','recovery','switch')}


def require(condition,message):
    if not condition:raise ValueError(message)


def protocol(reference):
    require(reference['sha256']==PROTOCOL_SHA256,'compact scope must use the committed prospective protocol')
    value=checked(reference)
    require(value['schema']=='gprme.compact_study.v1' and value['confirmatory'] is False,'compact exploratory scope required')
    require(value['search']['edges']==EDGES and value['search']['proposal_attempts_per_run']==6,'compact grid/budget changed')
    return value


def search_scope(identity):
    value=protocol(identity['compact_protocol']);s=value['search']
    require(identity['panel_assignment']==s['panel_assignment'],'compact assignment was redrawn')
    require(identity['panel_draw_id'] in s['panel_ids'] and identity['policy_seed']==s['policy_seeds'][s['panel_ids'].index(identity['panel_draw_id'])],'compact cohort subset changed')
    require(identity['proposal_limit']==s['proposal_attempts_per_run'],'compact attempt budget changed')
    require(identity['method'] in s['methods'],'compact searched method changed')
    require(identity['archive_revision']==REVISION,'compact archive revision required')
    require(identity['scalar_lambda']==s['scalar_lambda'] and identity['population_size']==s['scalar_population'],'fixed scalar configuration changed')
    require(identity['operator_revision']==s['operator_revision'] and identity['runtime_contract_revision']==s['runtime_contract_revision'] and identity['timing_mode']==s['timing'],'compact operator/runtime/timing changed')
    require(identity['confirmatory'] is False,'compact run cannot be confirmatory')
    return value


def fixed_edges(artifact):
    value=protocol(artifact['compact_protocol'])
    require(artifact['schema']=='gprme.compact_fixed_edges.v1' and artifact['status']=='prospectively_fixed_not_empirical','fixed grid cannot masquerade as empirical edges')
    require(artifact['edges']==value['search']['edges'] and artifact['evidence_class']=='prospective_user_authorized_compact_design','fixed compact edge contents changed')
    return artifact['edges']


def validate_search_identity(identity,panel_config,operator_contract=None,*,fixture=False):
    """Keep the immutable original draw implementation and64-attempt gate intact."""
    from .panel_assignment import assignment_for,validate_search_identity as original
    if 'compact_protocol' not in identity:
        return original(identity,panel_config,operator_contract,fixture=fixture)
    require(not fixture,'compact actual scope cannot use synthetic assignment fixtures')
    search_scope(identity)
    expected=assignment_for(identity['panel_assignment'],identity['method'],identity['policy_seed'],identity['bank'])
    require(identity['panel_draw_id']==expected['panel_draw_id'] and identity['parent_selection_seed']==expected['parent_selection_seed'],'compact parent RNG or panel mapping changed')
    require(panel_config['panel']==expected['panel'],'compact panel contents changed')
    bank=checked(identity['bank']);worlds={r['id']:r for r in bank['suites']['TRAIN']}
    require(set(panel_config['worlds'])==set(expected['runtime_generation_seeds']),'compact panel world set differs')
    for world,seed in expected['runtime_generation_seeds'].items():
        configured=panel_config['worlds'][world]
        require(configured['generation_seed']==seed,'compact paired generation stream differs')
        require(configured['seed']==worlds[world]['seed'] and configured['regime']==worlds[world]['regime'],'compact world differs from original TRAIN bank')
    contract=operator_contract if operator_contract is not None else identity['operator_contract']
    require(contract['seed']==expected['mutation_seed'] and contract['target_emitter']['seed']==expected['emitter_seed'],'compact mutation/emitter stream differs')
    return expected

COMPACT_SUITES=frozenset({'COMPACT_VALIDATION','COMPACT_TEST','COMPACT_MECHANISM','COMPACT_SCALING','COMPACT_NATIVE','COMPACT_TRANSFER'})

def require_job_freeze(freeze,spec):
    """Explicit exploratory namespace, distinct from original confirmatory gates."""
    from dataclasses import asdict
    from .search import canonical_hash
    require(spec.suite in COMPACT_SUITES,'unregistered compact job suite')
    require(isinstance(freeze,dict) and freeze.get('schema') in ('gprme.compact_validation_freeze.v1','gprme.compact_evaluation_freeze.v1'),'compact job requires its own freeze')
    require(freeze.get('status')=='FROZEN' and freeze.get('confirmatory') is False,'compact freeze must be explicit and exploratory')
    protocol(freeze['compact_protocol'])
    expected=canonical_hash({k:v for k,v in freeze.items() if k!='protocol_hash'})
    require(freeze.get('protocol_hash')==expected==spec.protocol_hash,'compact frozen contents/job hash changed')
    require((spec.suite=='COMPACT_VALIDATION')==(freeze['schema']=='gprme.compact_validation_freeze.v1'),'validation and evaluation freezes cannot be exchanged')
    require(spec.source_commit==freeze['source_commit'],'compact source commit changed')
    require(spec.model_revision==freeze['model_revision'] and spec.tokenizer_revision==freeze['tokenizer_revision'],'compact model/tokenizer revision changed')
    matrix=checked(freeze['matrix']);jobs=matrix['jobs']
    stripped=lambda j:{k:v for k,v in j.items() if k!='protocol_hash'}
    expected_job=stripped(asdict(spec));keys=[canonical_hash(stripped(row['job'])) for row in jobs]
    require(len(keys)==len(set(keys)),'duplicate compact frozen jobs')
    require(sum(stripped(row['job'])==expected_job for row in jobs)==1,'job absent or duplicated in prospective compact matrix')
    return expected
