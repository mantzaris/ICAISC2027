"""Per-transmitter bounded priority service, fragmentation and causal delivery."""
from collections import defaultdict, deque
from dataclasses import dataclass, asdict, is_dataclass
import heapq
import copy
import math
from .schema import canonical
from .world import keyed_rng


@dataclass
class Packet:
    message: str
    sender: str
    receiver: str
    index: int
    count: int
    size: int
    expiry: float
    payload: dict
    priority: int = 0


class Network:
    def __init__(self, world, bandwidth=2048):
        self.world=world; self.bandwidth=bandwidth
        self.queues=defaultdict(deque); self.buckets=defaultdict(float)
        self.inflight=[]; self.reassembly={}; self.delivered=set()
        self.sequence=0; self.heap_sequence=0; self.bytes_sent=0
        self.bytes_by_sender=defaultdict(int)
        self.events=[]
        # Optional registered interventions; defaults preserve the original link.
        self.sender_bandwidth={}
        self.link_loss={}

    def send(self,sender,receiver,payload,now,expiry,*,priority=0):
        if type(priority) is not int or not 0 <= priority <= 3:
            raise ValueError("message service priority outside shared classes")
        def wire(x):
            if is_dataclass(x): return asdict(x)
            if isinstance(x, dict): return {k:wire(v) for k,v in x.items()}
            if isinstance(x, (list,tuple)): return [wire(v) for v in x]
            return x
        # A queued packet is a value snapshot, never a live reference to sender memory.
        payload=copy.deepcopy(payload)
        encoded=canonical({'sender':sender,'receiver':receiver,'payload':wire(payload)}).encode()
        count=math.ceil(len(encoded)/480)
        self.sequence+=1; mid=f'm{self.sequence}'
        if count>128 or len(self.queues[sender])+count>512:
            self.events.append({'time':now,'kind':'queue_rejected','message':mid})
            return None
        for i in range(count):
            size=min(480,len(encoded)-480*i)+32
            self.queues[sender].append(Packet(mid,sender,receiver,i,count,size,expiry,payload,priority))
        # Stable sorting preserves FIFO within each class and fragment order.
        # Only unsent fragments are reordered; in-flight packets stay causal.
        self.queues[sender]=deque(sorted(self.queues[sender],key=lambda p:p.priority))
        self.events.append({'time':now,'kind':'message_queued','message':mid,'sender':sender,'receiver':receiver,'fragments':count,'bytes':len(encoded)+count*32,'priority':priority})
        return mid

    def tick(self, now, positions):
        for sender in sorted(self.queues):
            self.buckets[sender]=min(512.,self.buckets[sender]+self.sender_bandwidth.get(sender,self.bandwidth)*self.world.dt)
            q=self.queues[sender]
            while q:
                p=q[0]
                if now>p.expiry or sender not in positions:
                    q.popleft(); self.events.append({'time':now,'kind':'packet_expired','message':p.message,'fragment':p.index}); continue
                if p.size>self.buckets[sender]:
                    break
                q.popleft(); self.buckets[sender]-=p.size
                self.bytes_sent+=p.size; self.bytes_by_sender[sender]+=p.size
                self.events.append({'time':now,'kind':'packet_serviced','message':p.message,'fragment':p.index,'sender':sender,'receiver':p.receiver,'bytes':p.size})
                rng=keyed_rng(self.world.seed,'packet',sender,p.receiver,round(now,6),p.index)
                if p.receiver not in positions or not self.world.linked(positions[sender],positions[p.receiver],now) or rng.random()<self.link_loss.get((sender,p.receiver),self.world.loss):
                    self.events.append({'time':now,'kind':'packet_lost','message':p.message,'fragment':p.index}); continue
                delay=rng.uniform(*self.world.delay)
                for duplicate in range(1+int(rng.random()<.02)):
                    self.heap_sequence+=1
                    heapq.heappush(self.inflight,(now+delay+duplicate*.01,self.heap_sequence,p))
        completed=[]
        while self.inflight and self.inflight[0][0]<=now+1e-9:
            arrival,_,p=heapq.heappop(self.inflight)
            if now>p.expiry or p.receiver not in positions or p.message in self.delivered:
                continue
            record=self.reassembly.setdefault(p.message,{'parts':set(),'expiry':p.expiry})
            record['parts'].add(p.index)
            if len(record['parts'])==p.count:
                self.delivered.add(p.message); del self.reassembly[p.message]
                completed.append(p)
                self.events.append({'time':now,'kind':'message_delivered','message':p.message,'sender':p.sender,'receiver':p.receiver})
        self.reassembly={m:r for m,r in self.reassembly.items() if r['expiry']>=now}
        return completed
