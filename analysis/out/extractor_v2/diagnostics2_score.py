import csv,json
from pathlib import Path
ROOT=Path('.').resolve(); OUT=ROOT/'analysis/out/extractor_v2'
APPS={'vstorm':'vstorm-co__pydantic-ai-backend','azure':'Azure-Samples__chat-with-your-data-solution-accelerator','schniggie':'schniggie__openapi-anything'}
def rel(repo,path):
 base=(ROOT/'study_repos/corpus'/repo).resolve()
 try:
  p=Path(path)
  if not p.is_absolute(): p=base/p
  return p.resolve().relative_to(base).as_posix()
 except Exception: return ''
def strict_key(repo,p):
 q=p.get('qualified',''); file=p.get('file','')
 r=rel(repo,file)
 if file.startswith('<external') or not r:
  return ('EXT',q.split('.')[-1])
 return ('LOCAL',r,p.get('line',0),q.split('.')[-1])
def loose_key(p): return p.get('qualified','').split('.')[-1]
rows=[]; all_diff=[]
for app,repo in APPS.items():
 t=json.load(open(OUT/'dev_truth'/f'{app}.json'))['routes']; v=json.load(open(OUT/f'{app}_v2.json'))['routes']
 def k(r): return (r['path'],tuple(sorted(r.get('methods',[]))))
 T={k(r):r for r in t}; V={k(r):r for r in v}; common=set(T)&set(V)
 fl=fp=fn=s_tp=s_fp=s_fn=0
 for c in common:
  ts={loose_key(p) for p in T[c]['dependencies']}; gs={loose_key(p) for p in V[c]['providers'] if not p.get('unresolved')}
  fl+=len(ts&gs); fp+=len(gs-ts); fn+=len(ts-gs)
  tss={strict_key(repo,p) for p in T[c]['dependencies']}; gss={strict_key(repo,p) for p in V[c]['providers'] if not p.get('unresolved')}
  s_tp+=len(tss&gss); s_fp+=len(gss-tss); s_fn+=len(tss-gss)
  for x in sorted(gss-tss): all_diff.append((app,c,'strict_fp',x))
  for x in sorted(tss-gss): all_diff.append((app,c,'strict_fn',x))
 def pr(tp,fp,fn): return (tp/(tp+fp) if tp+fp else 0,tp/(tp+fn) if tp+fn else 0)
 p,r=pr(fl,fp,fn); ps,rs=pr(s_tp,s_fp,s_fn)
 rows.append({'app':app,'loose_tp':fl,'loose_fp':fp,'loose_fn':fn,'loose_precision':round(p,4),'loose_recall':round(r,4),'strict_tp':s_tp,'strict_fp':s_fp,'strict_fn':s_fn,'strict_precision':round(ps,4),'strict_recall':round(rs,4),'mechanical':'yes'})
with (OUT/'diagnostics2_scores.csv').open('w',newline='') as fh:
 w=csv.DictWriter(fh,fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
# pooled
def s(k): return sum(x[k] for x in rows)
def pr(tp,fp,fn): return (tp/(tp+fp) if tp+fp else 0,tp/(tp+fn) if tp+fn else 0)
p,r=pr(s('loose_tp'),s('loose_fp'),s('loose_fn')); ps,rs=pr(s('strict_tp'),s('strict_fp'),s('strict_fn'))
print(json.dumps({'rows':rows,'pooled_loose':[s('loose_tp'),s('loose_fp'),s('loose_fn'),round(p,4),round(r,4)],'pooled_strict':[s('strict_tp'),s('strict_fp'),s('strict_fn'),round(ps,4),round(rs,4)],'diffs':all_diff},indent=2))
