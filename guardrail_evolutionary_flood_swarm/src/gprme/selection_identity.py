"""Separate canonical deployed policy bytes from their provenance envelope."""
from copy import deepcopy
from .aggregate import checked
from .schema import digest


def canonical_selected_policy(envelope,*,read_reference=checked,fixture=False):
    """Resolve a selected-method row without hashing its added receipt pointer.

    A captured-input consumer may pass its checksum-checking reference resolver.
    Every executable field must match the clean record in the selection receipt;
    this function never strips arbitrary changed fields or repairs a policy.
    """
    receipt=read_reference(envelope['selection_evidence'])
    if (receipt.get('status')!='selected_frozen' or receipt.get('selection_split')!='VALIDATION' or
        receipt.get('evidence_class')!=('synthetic_selection_fixture' if fixture else 'actual_development_selection')):
        raise ValueError('complete selected-policy receipt with correct evidence lane required')
    policy=receipt['selected_policy']
    if envelope!={**policy,'selection_evidence':envelope['selection_evidence']}:
        raise ValueError('outer policy differs from canonical selected record')
    if (digest(policy)!=receipt['selected_policy_sha256'] or policy['method']!=receipt['method'] or
        policy['policy_seed']!=receipt['policy_seed'] or policy['genome_sha256']!=receipt['selected_genome_sha256'] or
        digest(policy['genome'])!=policy['genome_sha256']):
        raise ValueError('canonical deployment identity differs from receipt')
    return deepcopy(policy)
