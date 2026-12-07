import csv,json
from pathlib import Path
ROOT=Path('.').resolve(); OUT=ROOT/'analysis/out/extractor_v2'; T1=ROOT/'analysis/out/detect_v1/task1_v2/routes'
APPS={'vstorm':'vstorm-co__pydantic-ai-backend','azure':'Azure-Samples__chat-with-your-data-solution-accelerator','schniggie':'schniggie__openapi-anything'}
def relfile(repo,path):
 try: return Path(path).resolve().relative_to((ROOT/'study_repos/corpus'/repo).resolve()).as_posix()
 except Exception: return str(path)
rows=[]; mism=[]
for app,repo in APPS.items():
 tp=OUT/f'dev_truth/{app}.json'
 truth=json.load(open(tp if tp.exists() else T1/f'{app if app != "schniggie" else "schniggie__openapi-anything"}.json'))['routes']; v2=json.load(open(OUT/f'{app}_v21.json'))['routes']
 def key(r): return (r['path'],tuple(sorted(r.get('methods',[]))))
 T={key(r):r for r in truth}; G={key(r):r for r in v2}
 common=set(T)&set(G)
 tp=fp=fn=tp_s=fp_s=fn_s=0; hx=0; unresolved=0; reasons={}
 for k in common:
  ts={p['qualified'].split('.')[-1] for p in T[k]['dependencies']}
  gs={p['qualified'].split('.')[-1] for p in G[k]['providers'] if not p.get('unresolved')}
  tp+=len(ts&gs); fp+=len(gs-ts); fn+=len(ts-gs)
  tss={(relfile(repo,p.get('file','')),p.get('line',0),p['qualified'].split('.')[-1]) for p in T[k]['dependencies']}
  gss={(p.get('file',''),p.get('line',0),p['qualified'].split('.')[-1]) for p in G[k]['providers'] if not p.get('unresolved')}
  tp_s+=len(tss&gss); fp_s+=len(gss-tss); fn_s+=len(tss-gss)
  if ts==gs: hx+=1
  for p in G[k]['providers']:
   if p.get('unresolved'): unresolved+=1; reasons[p.get('reason','')]=reasons.get(p.get('reason',''),0)+1
  if ts!=gs: mism.append({'app':app,'route':k,'truth':sorted(ts),'v2':sorted(gs)})
 def pr(tp,fp,fn): return (tp/(tp+fp) if tp+fp else 0,tp/(tp+fn) if tp+fn else 0)
 p,r=pr(tp,fp,fn); ps,rs=pr(tp_s,fp_s,fn_s)
 rows.append({'app':app,'runtime_routes':len(T),'v2_routes':len(G),'matched_routes':len(common),'truth_pairs':tp+fn,'v2_pairs':tp+fp,'tp':tp,'fp':fp,'fn':fn,'precision':round(p,4),'recall':round(r,4),'strict_tp':tp_s,'strict_fp':fp_s,'strict_fn':fn_s,'strict_precision':round(ps,4),'strict_recall':round(rs,4),'handler_exact':hx,'handlers':len(common),'unresolved':unresolved,'reasons':';'.join(f'{k}={v}' for k,v in sorted(reasons.items())),'mechanical':'yes'})
with (OUT/'dev_per_app.csv').open('w',newline='') as fh:
 w=csv.DictWriter(fh,fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
# pooled
def s(k): return sum(x[k] for x in rows)
tp,fp,fn,tps,fps,fns=s('tp'),s('fp'),s('fn'),s('strict_tp'),s('strict_fp'),s('strict_fn')
def pr(tp,fp,fn): return (tp/(tp+fp) if tp+fp else 0,tp/(tp+fn) if tp+fn else 0)
p,r=pr(tp,fp,fn); ps,rs=pr(tps,fps,fns)
pooled=[{'key':'loose','tp':tp,'fp':fp,'fn':fn,'precision':round(p,4),'recall':round(r,4),'mechanical':'yes'},{'key':'strict','tp':tps,'fp':fps,'fn':fns,'precision':round(ps,4),'recall':round(rs,4),'mechanical':'yes'}]
with (OUT/'dev_pooled.csv').open('w',newline='') as fh:
 w=csv.DictWriter(fh,fieldnames=list(pooled[0].keys())); w.writeheader(); w.writerows(pooled)
with (OUT/'dev_mismatches.csv').open('w',newline='') as fh:
 w=csv.DictWriter(fh,fieldnames=['app','route','truth','v2','mechanical']); w.writeheader()
 for m in mism: w.writerow({**m,'mechanical':'yes'})
print(json.dumps({'per_app':rows,'pooled':pooled},indent=2))
