"""Fresh CUDA worlds. Latent metadata never enters an actor view."""
from dataclasses import dataclass
import torch
from .common import device, tensor, digest

SOURCES=["A","B","C","D"]
REGIMES=["stable","change","single_fault","shared_fault"]

def catalog():
    entries=[]
    for z in (0,1):
        entries.append([z,0,99])
        for cause in (1,2,3,4):
            for onset in (4,8):
                entries.append([z,cause,onset])
    return tensor(entries,dtype=torch.long)

def nominal_table(hypotheses, horizon=12):
    z,cause,onset=hypotheses.T
    time=torch.arange(horizon,device="cuda")[:,None,None]
    source=torch.arange(4,device="cuda")[None,None,:]
    active=time>=onset[None,:,None]
    state=z[None,:,None].expand(horizon,len(z),4).clone()
    old=(cause==4)[None,:,None]&~active
    state=torch.where(old,1-state,state)
    affected=(((cause==1)[None,:,None]&(source==0))
              |((cause==2)[None,:,None]&(source==1))
              |((cause==3)[None,:,None]&(source<2)))&active
    state=torch.where(affected,1-state,state)
    accuracy=tensor([.80,.85,.90,.94])[None,None,:]
    return torch.where(state.bool(),accuracy,1-accuracy)

@dataclass
class World:
    key: str
    split: str
    group: str
    regime: str
    condition: str
    values: torch.Tensor
    truth: int
    reports: list
    initial_probability: float = .5
    domain: str = "synthetic"
    start_time: str = ""
    source_names: tuple = ("A fast indicator","B medium indicator","C slow indicator","D independent check")
    likelihood: object = None
    oracle_predicate: str = ""

    def available_reports(self, epoch):
        return [r for r in self.reports if r["arrival"]<=epoch]

def report_packets(regime, fault, onset, condition, variant, split):
    # Mechanical context only, never target state or future outcome.
    templates_dev={
        "A": "Engineering bulletin: source A's indicator can reverse during relay servicing. The maintenance interval begins at epoch {onset}. Check another independent channel before interpreting its sign.",
        "B": "Instrument bulletin: a reversed calibration is possible on source B beginning at epoch {onset}. Its high indication may correspond to a low condition and vice versa.",
        "AB": "Provider bulletin: sources A and B use the same upstream relay. From epoch {onset}, a relay fault can invert both indicators together; their agreement may reflect one common failure.",
        "change": "Operations bulletin: a genuine change in the monitored process is plausible around epoch {onset}. Indicators may disagree because their observations were acquired at different times.",
        "normal": "Operations bulletin: no special maintenance or shared relay condition is known. Keep checking the data; this statement is background information, not a guarantee.",
    }
    templates_test={
        "A": "Service advisory. Channel A may have its polarity swapped by the scheduled work starting at step {onset}; independent corroboration is needed before using its indication.",
        "B": "Calibration advisory. Starting at step {onset}, channel B may encode the opposite sign during instrument work. Other sensing channels do not share this particular intervention.",
        "AB": "Architecture note. A and B are downstream of one service. A sign reversal at that service beginning at step {onset} would affect both, so two matching indications need not be two independent confirmations.",
        "change": "Process note. An actual transition is anticipated near step {onset}; a recent observation and an older observation may honestly describe different conditions.",
        "normal": "Routine status note. No exceptional source dependency or calibration operation is currently documented. Continue normal evidence assessment.",
    }
    templates=templates_test if split=="evaluation" else templates_dev
    useful={"stable":"normal","change":"change","single_fault":fault,"shared_fault":"AB"}[regime]
    incorrect={"normal":"AB","change":"A","A":"change","B":"AB","AB":"normal"}[useful]
    label=useful if condition=="useful" else incorrect
    if condition=="irrelevant":
        body="Facilities note: office paint colors and cafeteria opening times have changed. This administrative notice contains no information about sensing or the monitored process."
    else:
        body=templates[label].format(onset=onset)
    context="Monitoring protocol: A, B, C and D have different sampling times. A message about possible maintenance is a claim to assess, not a direct observation of the process."
    packets=[
        {"id":"r0","arrival":0,"text":context,"group":"protocol","expires":12},
        {"id":"r1","arrival":3,"text":body,"group":"operations","expires":10},
        {"id":"r2","arrival":7,"text":"Archived copy of the earlier bulletin. "+body,
         "group":"operations","expires":10},
    ]
    for r in packets:
        r["sha256"]=digest(r["text"].encode())
        r["issue_time"]=r["arrival"]
    return packets

def make_worlds(split="development", per_regime=8, conditions=("useful","irrelevant","misleading"), stress="none"):
    hypotheses=catalog();table=nominal_table(hypotheses)
    seed_base={"calibration":10000,"development":20000,"evaluation":30000,"stress":40000}[split]
    worlds=[]
    for regime_index,regime in enumerate(REGIMES):
        for index in range(per_regime):
            seed=seed_base+regime_index*1000+index
            generator=torch.Generator(device=device()).manual_seed(seed)
            z=int(torch.randint(2,(),generator=generator,device=device()))
            onset=4 if index%2==0 else 8
            # Cross source identity with onset rather than confounding A with
            # early faults and B with late faults.
            fault="A" if (index//2)%2==0 else "B"
            cause={"stable":0,"change":4,"single_fault":1 if fault=="A" else 2,"shared_fault":3}[regime]
            match=(hypotheses[:,0]==z)&(hypotheses[:,1]==cause)
            if cause: match &= hypotheses[:,2]==onset
            h=int(match.nonzero()[0])
            actual=table[:,h,:]
            if stress=="unmodeled_onset" and cause:
                onset=6
                actual=nominal_table(tensor([[z,cause,onset]],dtype=torch.long))[:,0,:]
            values=(torch.rand((12,4),generator=generator,device=device())<actual).long()
            for condition in conditions:
                key=f"{split}_{regime}_{index:03d}_{condition}"
                reports=report_packets(regime,fault,onset,condition,index,split)
                world=World(key,split,f"{split}_{regime}_{index:03d}",regime,condition,
                            values.clone(),z,reports)
                world.oracle_predicate={0:"nominal",1:"fault_A",2:"fault_B",3:"shared_AB",4:"world_change"}[cause]
                worlds.append(world)
    return worlds
