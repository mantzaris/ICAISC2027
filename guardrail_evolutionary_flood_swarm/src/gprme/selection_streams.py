"""Explicit training cohorts and prospective deployment RNG assignment."""
from .aggregate import checked
from .panel_assignment import load_assignment

GENERATIVE=('FULL','ORDINARY_QD','SCALAR_EVOLUTION','FIXED_LLM')
SEARCHED=GENERATIVE[:3]
METHODS=GENERATIVE+('MAPPO','CLASSICAL')


def require(value,message):
    if not value:raise ValueError(message)


def validate_seed_ranges(mapping,shared_groups,block_order):
    """A label is not an independent replicate; actual integer streams must fit.

    Within one cohort, an identical seed may deliberately repeat across worlds.
    Partially overlapping shifted ranges are rejected. Across model cohorts only
    explicitly listed searched-method CRNs on the SAME environmental row may
    share exact ranges. FIXED generation cohorts can never share a range.
    """
    sharing={}
    for n,group in enumerate(shared_groups):
        require(2<=len(group)<=3,'shared searched-method group must have2or3 members')
        require(len({m['method'] for m in group})==len(group) and all(m['method'] in SEARCHED for m in group),'shared groups cannot include fixed generation replicates')
        for member in group:
            key=(member['method'],member['policy_seed']);require(key not in sharing,'cohort occurs in multiple sharing groups');sharing[key]=n
    rows=[];mappo=[]
    for method,cohorts in mapping.items():
        require(method in METHODS,'unknown seed assignment method')
        for text_seed,worlds in cohorts.items():
            cohort=(method,int(text_seed));require(set(worlds)==set(block_order),'seed map missing/extra environmental blocks')
            for block in block_order:
                require(set(worlds[block])=={'0','1'},'both environmental realizations need explicit runtime seeds')
                for realization,seed in worlds[block].items():
                    require(type(seed) is int and 0<=seed<2**31-1024,'valid bounded explicit deployment seed required')
                    if method in GENERATIVE:rows.append((seed+1,seed+1024,cohort,block,realization))
                    elif method=='MAPPO':mappo.append((seed,cohort))
                    else:require(seed==0,'deterministic CLASSICAL seed must be0')
    for i,left in enumerate(rows):
        for right in rows[i+1:]:
            if max(left[0],right[0])>min(left[1],right[1]):continue
            same=left[:2]==right[:2]
            if left[2]==right[2]:require(same,'shifted overlapping runtime seed ranges within cohort');continue
            allowed=(left[2] in sharing and right[2] in sharing and sharing[left[2]]==sharing[right[2]] and left[3:]==right[3:] and same)
            require(allowed,'runtime seed ranges overlap independent cohorts or undeclared cross-world CRNs')
    for i,(seed,cohort) in enumerate(mappo):
        for other,group in mappo[i+1:]:require(seed!=other or cohort==group,'MAPPO action RNG shared across independent trained cohorts')
    for group in shared_groups:
        leader=group[0];expected=mapping[leader['method']][str(leader['policy_seed'])]
        require(all(mapping[v['method']][str(v['policy_seed'])]==expected for v in group),'declared searched CRNs must share every exact environmental-row seed')


def validate_stream_assignment(config,manifest):
    registry=checked(config['cohort_registry']);assignment=load_assignment(config['replicate_factors']['panel_assignment'])
    require(registry.get('schema')=='gprme.validation_cohorts.v1' and registry.get('status')=='reviewed_before_validation_outcomes','reviewed cohort registry required')
    require(registry['common_bank']==config['common_bank'] and set(registry['methods'])==set(METHODS),'complete registered method cohorts')
    registered_search=[v['policy_seed'] for v in assignment['panels'].values()]
    for method in METHODS:
        declared=registry['methods'][method];actual=manifest['methods'][method]
        require(declared['seed_kind']==actual['seed_kind'] and declared['seed_order']==actual['policy_seed_order'],'cohort seed order differs from reviewed registry')
        seeds=declared['seed_order']
        if method in SEARCHED:
            require(seeds==registered_search and declared['panel_assignment']==config['replicate_factors']['panel_assignment'],'searched cohort differs from actual assignment order')
        elif method=='MAPPO':
            training=checked(declared['training_configuration']);require(seeds==training['training_seeds'],'MAPPO cohort differs from captured full-training configuration')
            for seed in seeds:
                policy=actual['groups'][str(seed)]['candidates'][0];bundle=checked(policy['training_bundle'])
                require(bundle['config_sha256']==declared['training_configuration']['sha256']==policy['training_contract']['config_sha256'],'MAPPO selected checkpoint uses another cohort configuration')
        elif method=='FIXED_LLM':
            require(len(seeds)==5 and len(set(seeds))==5 and declared['sampling_unit']=='independent_runtime_generation_cohort','explicit five fixed-generation cohort registry required')
        else:require(seeds==[0],'single deterministic CLASSICAL cohort')
    streams=checked(config['generation_stream_registry'])
    require(streams.get('schema')=='gprme.validation_stream_assignment.v1' and streams.get('status')=='reviewed_before_validation_outcomes','prospective runtime stream assignment required')
    require(streams['cohort_registry']==config['cohort_registry'] and streams['world_realizations']==config['world_realizations'],'stream assignment cohort/environment mismatch')
    require(streams['per_episode_seed_reservation']==1024 and streams['generation_seed_map']==config['generation_seed_map'],'exact registered runtime RNG map required')
    for group in streams['shared_model_stream_groups']:
        require(len({next(p for p,v in assignment['panels'].items() if v['policy_seed']==m['policy_seed']) for m in group})==1,'shared searched streams must correspond to one actual panel factor level')
    require(set(config['generation_seed_map'])==set(METHODS),'complete method stream map required')
    for method in METHODS:require(set(config['generation_seed_map'][method])=={str(s) for s in registry['methods'][method]['seed_order']},'runtime cohort map differs from registry')
    validate_seed_ranges(config['generation_seed_map'],streams['shared_model_stream_groups'],list(checked(config['world_realizations'])['blocks']))
    return registry,streams
