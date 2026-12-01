"""Common development bank access and future test-bank hash boundaries.

This module contains no outcomes or comparator selection. Confirmatory worlds
cannot be constructed without the exact frozen split manifest. Development
worlds remain the recorded synthetic reference generator; native adapters may
wrap the returned world under their independently pinned contracts.
"""
import hashlib
import json
from pathlib import Path
import random
from .schema import digest
from .world import development_world
from .protocol import require_frozen

class ScenarioBank:
    def __init__(self,path):
        self.path=Path(path);raw=self.path.read_bytes();self.file_sha256=hashlib.sha256(raw).hexdigest()
        self.document=json.loads(raw)
        body={k:v for k,v in self.document.items() if k!='manifest_hash'}
        if self.document.get('manifest_hash')!=digest(body):raise ValueError('bank body checksum mismatch')
        self.scenarios={}
        for suite,entries in self.document['suites'].items():
            for row in entries:
                if row['id'] in self.scenarios:raise ValueError('overlapping scenario identity')
                if row['regime'] not in ('healthy','partition','host','sensor','mixed'):raise ValueError('unsupported registered regime')
                self.scenarios[row['id']]=(suite,row)
        sets=[{r['seed'] for r in entries} for entries in self.document['suites'].values()]
        for i,left in enumerate(sets):
            for right in sets[i+1:]:
                if left&right:raise ValueError('scenario seeds overlap distinct banks')
    def world(self,identifier,*,frozen_protocol=None):
        suite,row=self.scenarios[identifier]
        if suite not in ('TRAIN','VALIDATION','DEVELOPMENT_TUNING'):
            if frozen_protocol is None:raise ValueError('confirmatory world access requires completed freeze')
            require_frozen(frozen_protocol)
            if frozen_protocol['split_manifest_sha256']!=self.file_sha256:raise ValueError('frozen split manifest mismatch')
        return development_world(row['seed'],row.get('bodies',8),row['regime'],row.get('horizon',180.))
    def training_panel(self,search_seed):
        if search_seed not in self.document['policy_seeds']:raise ValueError('unregistered search seed')
        panel=self.document['training_panels'][str(search_seed)]
        for role,identifier in panel.items():
            suite,row=self.scenarios[identifier]
            if suite!='TRAIN' or row['regime']!=('host' if role=='fault' else role):raise ValueError('unbalanced panel')
        return dict(panel)
