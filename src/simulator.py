from dataclasses import dataclass
from collections import OrderedDict, deque, defaultdict
import math
import numpy as np

@dataclass
class Config:
    pages: int = 4096
    capacity: int = 512
    page_size: int = 4096
    local_ns: float = 100
    remote_ns: float = 300
    bandwidth_gbps: float = 10
    fixed_ns: float = 100
    threshold: int = 4
    window: int = 1000
    margin: float = 1.2
    cooldown: int = 1000
    def __post_init__(self):
        if not (self.pages > 0 and 0 <= self.capacity <= self.pages and self.page_size > 0 and self.bandwidth_gbps > 0 and self.threshold > 0 and self.window > 0 and self.cooldown >= 0 and self.margin >= 1 and 0 <= self.local_ns <= self.remote_ns and self.fixed_ns >= 0):
            raise ValueError('invalid configuration')
    @property
    def transfer_ns(self):
        return self.fixed_ns + self.page_size / self.bandwidth_gbps # GB/s = bytes/ns

def simulate(trace, cfg, policy):
    if policy not in ('static','count','cost'): raise ValueError('unknown policy')
    local = OrderedDict((i,None) for i in range(cfg.capacity))
    counters = defaultdict(int) 
    recent = defaultdict(int)
    history = deque()
    last_move = {}
    delays=[]; local_hits=promotions=evictions=0; migration_ns=0.0
    for t, page0 in enumerate(trace):
        page=int(page0)
        if page < 0 or page >= cfg.pages: raise ValueError('invalid page')
        while history and history[0][0] <= t-cfg.window:
            _, old=history.popleft(); recent[old]-=1
        history.append((t,page)); recent[page]+=1
        hit=page in local
        local_hits += hit
        delay=cfg.local_ns if hit else cfg.remote_ns
        if hit: local.move_to_end(page)
        elif cfg.capacity and policy != 'static':
            counters[page]+=1
            victim=next(iter(local)) if len(local)==cfg.capacity else None
            cost=cfg.transfer_ns*(1+(victim is not None))
            if policy=='count': decision=counters[page]>=cfg.threshold
            else:
                benefit=recent[page]*(cfg.remote_ns-cfg.local_ns)
                decision=benefit > cfg.margin*cost and t-last_move.get(page,-cfg.cooldown)>=cfg.cooldown
            if decision:
                if victim is not None:
                    local.popitem(last=False); evictions+=1; counters[victim]=0; last_move[victim]=t
                local[page]=None; promotions+=1; counters[page]=0; last_move[page]=t
                migration_ns+=cost; delay+=cost
        delays.append(delay)
    a=np.asarray(delays,dtype=float); n=len(a); total=float(a.sum())
    return dict(accesses=n,local_accesses=int(local_hits),remote_accesses=n-int(local_hits),total_ns=total,mean_ns=total/n if n else 0,median_ns=float(np.percentile(a,50)) if n else 0,p95_ns=float(np.percentile(a,95)) if n else 0,p99_ns=float(np.percentile(a,99)) if n else 0,throughput=1e9*n/total if total else 0,local_fraction=local_hits/n if n else 0,remote_fraction=1-local_hits/n if n else 0,promotions=promotions,evictions=evictions,traffic_bytes=(promotions+evictions)*cfg.page_size,migration_ns=migration_ns,migration_fraction=migration_ns/total if total else 0,final_local_pages=list(local))
