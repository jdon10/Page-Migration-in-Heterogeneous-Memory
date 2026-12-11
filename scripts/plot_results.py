import os
os.environ.setdefault('MPLCONFIGDIR','/tmp/trackb-mpl')
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

df=pd.read_csv('data/raw/runs.csv'); Path('plots').mkdir(exist_ok=True)
colors={'static':'#555555','count':'#df8f2d','cost':'#2878a4'}
for exp,metric in [('baseline','mean_ns'),('baseline','speedup'),('baseline','local_fraction'),
                   ('baseline','promotions'),('baseline','traffic_bytes'),('baseline','p95_ns'),('baseline','p99_ns'),
                   ('capacity','mean_ns'),('latency','mean_ns'),('bandwidth','mean_ns'),('page_size','mean_ns'),
                   ('phase','mean_ns'),('threshold','mean_ns'),('margin','mean_ns')]:
    subset=df[df.experiment==exp]; fig,ax=plt.subplots(figsize=(7,4.2))
    for policy in colors:
        g=subset[subset.policy==policy].groupby('value',sort=False)[metric].agg(['mean','std']).fillna(0)
        x=list(range(len(g))); ax.errorbar(x,g['mean'],yerr=g['std'],marker='o',capsize=3,label=policy,color=colors[policy])
        ax.set_xticks(x,[str(v) for v in g.index],rotation=20)
    ax.set_xlabel(exp.replace('_',' ')); ax.set_ylabel(metric.replace('_',' ')); ax.legend()
    ax.grid(alpha=.25); fig.tight_layout(); fig.savefig(f'plots/{exp}_{metric}.png',dpi=200); plt.close(fig)
fig,ax=plt.subplots(); x=[150,200,300,500,1000]; ax.plot(x,[2*(100+4096/10)/(v-100) for v in x],marker='o')
ax.set(xlabel='Remote latency (ns)',ylabel='Break-even future accesses',title='Two transfers, 4 KiB, 10 GB/s')
ax.grid(alpha=.25); fig.tight_layout(); fig.savefig('plots/analytical_break_even.png',dpi=200)
