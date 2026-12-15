import csv,json,multiprocessing as mp,sys
from pathlib import Path
import importlib.util
ROOT=Path('.').resolve(); OUT=ROOT/'analysis/out/detect_v1/recon_v1'
spec=importlib.util.spec_from_file_location('rq1',ROOT/'analysis/rq1_confound_pass.py'); rq1=importlib.util.module_from_spec(spec); spec.loader.exec_module(rq1)
sys.modules['rq1']=rq1
v4=rq1.load_reports('v4',True); v5=rq1.load_reports('v5',False)
tasks=[]
for s in sorted(v4):
 prod=sorted({f['rel'] for f in v4[s]['files'] if not f['is_test']})
 tests=sorted({f['rel'] for f in v4[s]['files'] if f['is_test']})
 extra=[]
 for e in v5.get(s,{}).get('edges',[]):
  for k in ('source_file','target_file'):
   r=rq1.rel_from_abs(e.get(k,''),s)
   if r and r not in set(prod) and r not in set(tests): extra.append(r)
 tasks.append((s,prod,sorted(set(tests)|set(extra))))
with mp.get_context('fork').Pool(processes=min(8,mp.cpu_count() or 1)) as pool:
 scans={x['stem']:x for x in pool.map(rq1.scan_repo,tasks,chunksize=1)}
by={s:rq1.build_by_name(scans.get(s,{})) for s in v4}
base_h=rq1.load_handler_records(v4); alias_h=rq1.augment_handlers(base_h,scans,by,'router')
base_e=rq1.make_edges(v5,base_h,scans,by,'baseline'); alias_e=rq1.make_edges(v5,alias_h,scans,by,'router')
bx=rq1.exposure_bundle(base_h,base_e,scans,by,collect_hits=True)
ax=rq1.exposure_bundle(alias_h,alias_e,scans,by,collect_hits=True)
def aset(h,x):
 out=set()
 for stem,hs in h.items():
  for z in hs:
   if z['is_async'] and x['hits'].get((stem,z['key'])): out.add((stem,z['key']))
 return out
B=aset(base_h,bx); A=aset(alias_h,ax)
rows=[{'metric':'alias_aware_async_exposed','count':len(A),'mechanical':'yes'},
 {'metric':'stitched_baseline_async_exposed','count':len(B),'mechanical':'yes'},
 {'metric':'alias_aware_not_baseline','count':len(A-B),'mechanical':'yes'},
 {'metric':'alias_aware_not_baseline_share_pct','count':round(100*len(A-B)/len(A),4) if A else 0,'mechanical':'yes'},
 {'metric':'baseline_not_alias_aware','count':len(B-A),'mechanical':'yes'},
 {'metric':'overlap','count':len(A&B),'mechanical':'yes'}]
with (OUT/'invisible_share.csv').open('w',newline='') as fh:
 w=csv.DictWriter(fh,fieldnames=['metric','count','mechanical']); w.writeheader(); w.writerows(rows)
print(json.dumps(rows,indent=2))
