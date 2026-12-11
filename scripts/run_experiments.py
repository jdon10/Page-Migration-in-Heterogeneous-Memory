import argparse, json, sys
from pathlib import Path
from dataclasses import asdict, replace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pandas as pd
from src.simulator import Config, simulate
from src.workloads import generate

def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--quick',action='store_true'); args=parser.parse_args()
    n=3000 if args.quick else 20000; seeds=[11] if args.quick else [11,12,13,14,15]
    cases=[('baseline',k,'workload',k,{}) for k in ['stable','phase','uniform','stream']]
    for exp,key,values in [('capacity','capacity',[205,410,512,1024,2048]),('latency','remote_ns',[150,200,300,500,1000]),
                           ('bandwidth','bandwidth_gbps',[1,5,10,20,40]),('page_size','page_size',[4096,16384,65536,2097152]),
                           ('phase','phase',[500,2000,5000,10000]),('threshold','threshold',[2,4,8,16]),('margin','margin',[1,1.2,2,4])]:
        for v in values: cases.append((exp,'phase' if exp=='phase' else 'stable',key,v,{key:v} if key!='phase' else {}))
    rows=[]
    for exp,work,key,value,changes in cases:
        c=replace(Config(),**changes)
        for seed in seeds:
            trace=generate(work,c.pages,n,seed,phase=value if exp=='phase' else 5000)
            for policy in ('static','count','cost'):
                result=simulate(trace,c,policy); result.pop('final_local_pages')
                rows.append(dict(experiment=exp,workload=work,variable=key,value=value,seed=seed,policy=policy,**asdict(c),**result))
    df=pd.DataFrame(rows)
    base=df[df.policy=='static'][['experiment','workload','value','seed','total_ns']].rename(columns={'total_ns':'static_ns'})
    df=df.merge(base,on=['experiment','workload','value','seed'],validate='many_to_one'); df['speedup']=df.static_ns/df.total_ns
    Path('data/raw').mkdir(parents=True,exist_ok=True); Path('data/processed').mkdir(parents=True,exist_ok=True)
    df.to_csv('data/raw/runs.csv',index=False)
    metrics=['mean_ns','median_ns','p95_ns','p99_ns','local_fraction','promotions','evictions',
             'traffic_bytes','migration_ns','migration_fraction','speedup','total_ns','throughput']
    df.groupby(['experiment','workload','variable','value','policy'],dropna=False)[metrics].agg(['mean','std','min','max']).to_csv('data/processed/summary.csv')
    print(f'{len(df)} runs, {len(cases)} cases, {len(seeds)} seed(s), {n} accesses each')
if __name__=='__main__': 
    main()
