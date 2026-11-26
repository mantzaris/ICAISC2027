"""CUDA follow-up policies; no changes to the frozen first-study source."""
import hashlib
import json
from dataclasses import dataclass, asdict, replace
from functools import lru_cache

import torch

from src.acquisition import choose, cost_denominator, decision_belief, entropy, monitor
from src.baseline import filtered_belief
from src.baseline_recent import FEEDBACK_METHODS, tempered_belief
from src.memory import memory_record, parse_belief
from src.simulator import Episode

BASELINES = ('bed_recent', 'feedback', 'bed_soft', 'fixed')
NEW_METHODS = ('paced', 'segmented', 'paced_no_hold', 'paced_no_pacing',
               'segmented_uniform', 'segmented_single', 'segmented_unpaced',
               'segmented_static', 'segmented_no_hold')
METHODS = BASELINES + NEW_METHODS


@dataclass(frozen=True)
class Options:
    window: int = 32
    proposal_power: float = .25
    proposal_floor: float = .2
    probability_floor: float = .02
    hold: bool = True
    pacing: bool = True
    multi_fault: bool = True
    temporal: bool = True

    def to_dict(self):
        return asdict(self)


def options_for(method, options):
    changes = {}
    if method in ('paced_no_hold', 'segmented_no_hold'): changes['hold'] = False
    if method in ('paced_no_pacing', 'segmented_unpaced'): changes['pacing'] = False
    if method == 'segmented_uniform': changes['proposal_power'] = 0.
    if method == 'segmented_single': changes['multi_fault'] = False
    if method == 'segmented_static': changes['temporal'] = False
    return replace(options, **changes)


class FollowupEpisode(Episode):
    def __init__(self, world, method, options=Options()):
        if method not in METHODS: raise ValueError(method)
        base_method = method if method in BASELINES else ('raw' if method.startswith('segmented') else 'feedback')
        super().__init__(world, base_method)
        self.policy_id = method
        self.options = options_for(method, options)
        self.last_evidence_count = -1
        self.latest_generated = self.previous_belief.clone()
        self.segment_state = None


@lru_cache(maxsize=512)
def _catalog_metadata(epoch, window, multi_fault, temporal):
    times = list(range(max(0, epoch-window), epoch+1)) if temporal else [0]
    masks = [1, 2, 4, 8]
    if multi_fault: masks += [3, 5, 9, 6, 10, 12]
    rows = []
    for z in (0, 1):
        rows.append((z, 0, 0, 0, 0, 0.))  # state, category, kind, mask, time, strength
        for tau in times: rows.append((z, 1, 1, 0, tau, 0.))
        for mask in masks:
            single = mask in (1, 2, 4, 8)
            category = 2 + (mask.bit_length()-1) if single else 6
            for tau in times:
                for strength in (.5, 1.): rows.append((z, category, 2, mask, tau, strength))
        rows.append((z, 6, 3, 0, 0, 0.))
    return tuple(rows)


def program_probabilities(catalog, sources, acquisitions, model, response_lag):
    """P(report=1 | temporal program), using only generated source likelihoods."""
    z, category, kind, mask, change, strength = catalog.T
    z = z.long(); kind = kind.long(); mask = mask.long()
    effective = (acquisitions - (sources == 1)*response_lag).clamp_min(0)
    before = effective[None, :] < change[:, None]
    is_change = (kind == 1)[:, None]
    if getattr(model, 'static_programs', False): is_change = torch.zeros_like(is_change)
    state_at_reading = torch.where(is_change & before, 1-z[:, None], z[:, None]).long()
    nominal = model.table[0, sources[None, :], state_at_reading, 0, 1]
    biased = model.table[0, sources[None, :], z[:, None], (sources+2)[None, :], 1]
    affected = ((mask[:, None] & (1 << sources)[None, :]) != 0) & ((kind == 2)[:, None])
    affected &= acquisitions[None, :] >= change[:, None]
    p = torch.where(affected, nominal + strength[:, None]*(biased-nominal), nominal)
    return torch.where((kind == 3)[:, None], torch.full_like(p, .5), p)


def segment_update(e, model):
    options = e.options
    metadata = _catalog_metadata(e.epoch, options.window, options.multi_fault, options.temporal)
    catalog = torch.tensor(metadata, device='cuda', dtype=torch.float32)
    groups = catalog[:, 0].long()*7 + catalog[:, 1].long()
    count = torch.bincount(groups, minlength=14).float()
    proposal = (1-options.proposal_floor)*e.latest_generated.flatten() + options.proposal_floor/14
    log_prior = options.proposal_power*proposal[groups].clamp_min(1e-12).log() - count[groups].log()
    available = {r['id'] for r in e.policy_view()['observations']}
    rows = [r for r in e.observations if r.observation_id in available and r.value is not None
            and e.epoch-r.acquisition_tick/e.config.tick_scale <= options.window]
    old_static = getattr(model, 'static_programs', False)
    model.static_programs = not options.temporal
    if rows:
        sources = torch.tensor([r.source for r in rows], device='cuda')
        acquired = torch.tensor([r.acquisition_tick/e.config.tick_scale for r in rows], device='cuda')
        values = torch.tensor([r.value for r in rows], device='cuda')
        probabilities = program_probabilities(catalog, sources, acquired, model, getattr(e.world, 'response_lag', 1))
        probabilities = probabilities.clamp(options.probability_floor, 1-options.probability_floor)
        likelihood = torch.where(values[None, :] == 1, probabilities, 1-probabilities)
        log_prior = log_prior + likelihood.log().sum(1)
    model.static_programs = old_static
    posterior = log_prior.softmax(0)
    base = torch.zeros(14, device='cuda').scatter_add_(0, groups, posterior).reshape(2, 7)
    e.segment_state = {'catalog': catalog, 'posterior': posterior, 'groups': groups, 'count': count}
    indices = posterior.topk(min(8, len(posterior))).indices
    explanation = [{'state': int(catalog[i,0].item()), 'cause': int(catalog[i,1].item()),
                    'kind': int(catalog[i,2].item()), 'fault_mask': int(catalog[i,3].item()),
                    'change_epoch': int(catalog[i,4].item()), 'strength': catalog[i,5].item(),
                    'mass': posterior[i].item()} for i in indices]
    return base, {'programs': len(catalog), 'retained_reports': len(rows), 'top_programs': explanation,
                  'proposal_power': options.proposal_power, 'window': options.window,
                  'posterior_sha256': hashlib.sha256(posterior.detach().cpu().numpy().tobytes()).hexdigest()}


def segment_information(e, model):
    state = e.segment_state
    posterior = state['posterior']
    floor = e.config.support_floor
    posterior = (1-floor)*posterior + floor/(14*state['count'][state['groups']])
    sources = torch.arange(4, device='cuda')
    acquired = torch.tensor([e.world.sample_tick(s, e.epoch)/e.config.tick_scale for s in range(4)], device='cuda')
    old_static = getattr(model, 'static_programs', False)
    model.static_programs = not e.options.temporal
    p = program_probabilities(state['catalog'], sources, acquired, model, getattr(e.world, 'response_lag', 1))
    model.static_programs = old_static
    p = p.clamp(e.options.probability_floor, 1-e.options.probability_floor)
    likelihood = torch.stack((1-p, p), dim=-1)
    joint = posterior[:, None, None]*likelihood
    predictive = joint.sum(0)
    full_gain = entropy(predictive) - (posterior[:, None]*entropy(likelihood)).sum(0)
    z = state['catalog'][:, 0].long()
    state_mass = torch.zeros(2, device='cuda').scatter_add_(0, z, posterior)
    state_joint = torch.zeros((2, 4, 2), device='cuda').index_add_(0, z, joint)
    conditional = state_joint/state_mass[:, None, None].clamp_min(1e-12)
    world_gain = entropy(predictive) - (state_mass[:, None]*entropy(conditional)).sum(0)
    return {'predictive': predictive, 'world': world_gain.clamp_min(0),
            'joint': full_gain.clamp_min(0), 'diagnostic': (full_gain-world_gain).clamp_min(0)}


def choose_segment(e, model):
    info = segment_information(e, model)
    denom = cost_denominator(e)
    score = info['joint']/denom
    feasible = e.feasible()
    residuals, gate = monitor(e)
    ranked = torch.argsort(score, descending=True, stable=True)
    candidates = ranked[feasible[ranked]]
    action = int(candidates[0].item()) if len(candidates) and score[candidates[0]].item() > 1e-10 else -1
    trace = {'world_gain': info['world'].tolist(), 'diagnostic_gain': info['diagnostic'].tolist(),
             'joint_gain': info['joint'].tolist(), 'forecast_one': info['predictive'][:,1].tolist(),
             'gate': gate.item(), 'source_excess_error': residuals.tolist(),
             'cost_denominator': denom.tolist(), 'score': score.tolist(), 'feasible': feasible.tolist(),
             'selection_rule': 'segment_information' if action >= 0 else 'wait_no_positive_feasible_gain'}
    return action, trace


def paced_choice(e, action, trace):
    """Time releases and resource protection cannot inspect hidden event metadata."""
    costs = e.world.costs
    spent = e.initial_resources-e.resources
    fraction = min((e.epoch+1)/e.config.horizon, 1.)
    limit = e.initial_resources[:2]*fraction + costs[3, :2]
    credit = limit-spent[:2]
    hard = e.feasible()
    pacing = (costs[:, :2] <= credit[None, :]+1e-6).all(1)
    preserved = (e.resources[:2][None, :]-costs[:, :2] >= e.resources[2]*costs[3, :2][None, :]-1e-6).all(1)
    initial_k = int(e.initial_resources[2].item())
    used_k = int((e.initial_resources[2]-e.resources[2]).item())
    released = min(initial_k, int(initial_k*fraction+.5))
    due = used_k < released
    feasible = hard & pacing & preserved
    feasible[3] = bool(hard[3].item() and pacing[3].item() and due)
    if due:
        action = 3 if bool(feasible[3].item()) else -1
        rule = 'released_verification' if action == 3 else 'wait_for_verification_credit'
    else:
        score = torch.tensor(trace['score'], device='cuda')
        ranked = torch.argsort(score, descending=True, stable=True)
        candidates = ranked[feasible[ranked]]
        action = int(candidates[0].item()) if len(candidates) and score[candidates[0]].item() > 1e-10 else -1
        rule = 'paced_information' if action >= 0 else 'wait_for_pacing_credit'
    trace.update(hard_feasible=hard.tolist(), feasible=feasible.tolist(), pacing_credit=credit.tolist(),
                 released_checks=released, used_checks=used_k, check_due=due, selection_rule=rule)
    return action, trace


def step(e, model, output, bed_threshold=.1):
    view, memory = e.policy_view(), memory_record(e)
    parse_error = None
    try:
        if output['text'] is not None:
            generated, revision, evidence = parse_belief(output['text'], e)
        else:
            generated, revision, evidence = e.previous_belief, e.previous_note, []
        if output['finish_reason'] == 'length': raise ValueError('Output hit the generation limit')
    except (ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
        generated, revision, evidence = e.previous_belief, e.previous_note, []
        parse_error = str(exc)
    if parse_error is None and output['text'] is not None:
        e.latest_generated = generated
    evidence_count = sum(r.value is not None for r in e.observations)
    new_evidence = evidence_count != e.last_evidence_count
    new_method = e.policy_id in NEW_METHODS
    hold = new_method and e.options.hold and not new_evidence
    base, filter_record = generated, None
    if parse_error is not None or hold:
        base = e.previous_belief
        filter_record = {'held_without_new_evidence': hold}
    elif e.policy_id.startswith('segmented'):
        base, filter_record = segment_update(e, model)
    elif e.method in ('bed_recent',)+FEEDBACK_METHODS:
        base, filter_record = tempered_belief(generated, e, model, e.config.bed_half_life)
    elif e.method == 'bed_soft':
        base, filter_record = filtered_belief(generated, e, model, threshold=bed_threshold, soft=True)
    belief, reopening = decision_belief(e, base)
    if e.policy_id.startswith('segmented') and e.segment_state is not None:
        action, trace = choose_segment(e, model)
    else:
        action, trace = choose(e, belief, model.likelihoods(e))
    if new_method and e.options.pacing:
        action, trace = paced_choice(e, action, trace)
    if parse_error is not None:
        action = -1
        trace['selection_rule'] = 'invalid_output_wait'
    # All decision traces expose the Pareto options under their actual feasible set.
    objectives = torch.cat((-torch.tensor(trace['world_gain'],device='cuda')[:,None],
                            -torch.tensor(trace['diagnostic_gain'],device='cuda')[:,None], costs(e),
                            torch.tensor(e.world.delays,device='cuda')[:,None]), 1)
    dominates = (objectives[:,None] <= objectives[None,:]).all(-1) & (objectives[:,None] < objectives[None,:]).any(-1)
    feasible = torch.tensor(trace['feasible'], device='cuda')
    trace['nondominated'] = (feasible & ~(dominates & feasible[:,None]).any(0)).tolist()
    record = {'epoch': e.epoch, 'method': e.policy_id, 'view': view, 'memory': memory,
              'generation': output, 'parse_error': parse_error, 'belief': belief.tolist(),
              'base_belief': base.tolist(), 'reopening': reopening, 'revision': revision,
              'evidence': evidence, 'baseline_filter': filter_record, 'trace': trace, 'action': action}
    e.previous_belief, e.previous_note = base, revision
    if parse_error is None: e.last_evidence_count = evidence_count
    return record, belief[1].sum()


def costs(e):
    return e.world.costs
