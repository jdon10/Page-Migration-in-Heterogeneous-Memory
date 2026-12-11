import numpy as np

def generate(kind, pages, n, seed, phase=5000):
    rng=np.random.default_rng(seed)
    hot=max(1,min(pages//16,128))
    trace=np.empty(n,dtype=np.int32)
    if kind=='stream': return np.arange(n,dtype=np.int32)%pages
    if kind=='uniform': return rng.integers(0,pages,n,dtype=np.int32)
    if kind not in ('stable','phase'): raise ValueError('unknown workload')
    for start in range(0,n,phase if kind=='phase' else n):
        end=min(n,start+(phase if kind=='phase' else n))
        size=end-start
        hotpages=rng.choice(pages,hot,replace=False)
        use=rng.random(size)<0.9
        trace[start:end]=np.where(use,rng.choice(hotpages,size),rng.integers(0,pages,size))
    return trace
