"""Pinned upstream EIG validation and a limited native animal-question smoke test."""
import ast
import hashlib
import json
import math
from pathlib import Path
import torch
from src.acquisition import information


def upstream_helpers(root):
    path = root / 'baselines/upstream/utils.py'
    names = {'_safe_entropy_term', 'ensemble_binary_entropy', 'average_binary_entropy'}
    module = ast.parse(path.read_text())
    selected = ast.Module(body=[n for n in module.body if isinstance(n, ast.FunctionDef) and n.name in names], type_ignores=[])
    namespace = {'math': math}
    exec(compile(selected, str(path), 'exec'), namespace)
    return namespace, hashlib.sha256(path.read_bytes()).hexdigest()


def run_checks(model):
    root = model.root
    upstream, sha = upstream_helpers(root)
    results = []
    for name, p in [('uninformative_noise', [.5]*14), ('deterministic_split', [0.]*7+[1.]*7),
                    ('noisy_split', [.1]*7+[.9]*7), ('heterogeneous', [i/13 for i in range(14)])]:
        b = torch.full((2,7), 1/14, device='cuda')
        pt = torch.tensor(p, device='cuda').reshape(2,7)
        l = torch.stack((1-pt,pt),-1)[None].repeat(4,1,1,1)
        gpu = float(information(b,l)['joint'][0].item())
        # CPU arithmetic is limited to validating the unmodified reference helpers.
        reference = (upstream['ensemble_binary_entropy'](p)-upstream['average_binary_entropy']([(v,1-v) for v in p]))*math.log(2)
        assert abs(gpu-reference)<1e-6
        results.append({'case':name,'cuda_nats':gpu,'upstream_nats':reference})

    animals=['elephant','giraffe','shark','eagle']
    questions=['Does the animal primarily live underwater?', 'Does the animal have a trunk?', 'Is the animal a mammal?']
    prompts=[model.chat([{'role':'system','content':'Estimate the probability that the answer is yes. Return JSON with probability between 0 and 1.'},
                        {'role':'user','content':f'The animal is {a}. Question: {q}'}]) for q in questions for a in animals]
    schema={'type':'object','properties':{'probability':{'type':'number'}},'required':['probability'],'additionalProperties':False}
    params=model.SamplingParams(temperature=0,max_tokens=32,guided_decoding=model.GuidedDecodingParams(json=schema))
    outputs=model.engine.generate(prompts,params,use_tqdm=False)
    raw=[o.outputs[0].text for o in outputs]
    p=torch.tensor([json.loads(s)['probability'] for s in raw],device='cuda').reshape(3,4).clamp(1e-6,1-1e-6)
    alive=torch.ones(4,dtype=torch.bool,device='cuda')
    target_answers=[0,1,1]  # Known elephant answers, used only in this reference smoke check.
    turns=[]
    available=torch.ones(3,dtype=torch.bool,device='cuda')
    for _ in range(3):
        weights=alive.float()/alive.sum()
        mean=(p*weights).sum(1)
        H=lambda x: -x*x.log()-(1-x)*(1-x).log()
        gain=H(mean)-(H(p)*weights).sum(1)
        action=int(gain.masked_fill(~available,-torch.inf).argmax().item())
        answer=target_answers[action]
        observed=p[action] if answer else 1-p[action]
        alive &= observed>=.7
        available[action]=False
        turns.append({'question':questions[action],'answer':answer,'gain_nats':float(gain[action].item()),'remaining':[a for a,v in zip(animals,alive.tolist()) if v]})
        if int(alive.sum().item())<=1: break
    assert bool(alive[0].item()), 'Native filter excluded the known target'
    result={'upstream_revision':'476d6df917d7b91ad8869667192b06a2e0f22b80','utils_sha256':sha,
            'information_checks':results,'native_smoke':{'scope':'Question selection and compatibility filtering with a fixed native animal pool; not the full upstream benchmark CLI.',
            'animals':animals,'questions':questions,'raw_generations':raw,'turns':turns}}
    (root/'baselines/reference_results.json').write_text(json.dumps(result,indent=2)+'\n')
    return result

if __name__=='__main__':
    from src.model import GenerativeModel
    run_checks(GenerativeModel())
