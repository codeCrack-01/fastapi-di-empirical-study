import csv,json,importlib.util
from pathlib import Path
ROOT=Path('.').resolve(); OUT=ROOT/'analysis/out/detect_v1/recon_v1'; T1V2=ROOT/'analysis/out/detect_v1/task1_v2'
spec=importlib.util.spec_from_file_location('cmp',T1V2/'compare.py'); cmp=importlib.util.module_from_spec(spec); spec.loader.exec_module(cmp)
apps=cmp.apps_map(); alias=cmp.load_alias(); base={repo:cmp.load_baseline(repo) for repo in apps.values()}
rows=[]
for app,repo in apps.items():
 p=T1V2/'routes'/f'{app}.json'
 if not p.exists(): continue
 data=json.loads(p.read_text())
 list_pairs=0; unique_named=0; unique_all=0; inst=0
 tp_b=fp_b=fn_b=tp_a=fp_a=fn_a=0
 tp_ba=fp_ba=fn_ba=tp_aa=fp_aa=fn_aa=0
 for rt in data['routes']:
  deps=rt['dependencies']; list_pairs+=len(deps)
  named={d['name'].split('.')[-1] for d in deps if d.get('name')}
  allk=set()
  for d in deps:
   if d.get('name'): allk.add(d['name'].split('.')[-1])
   elif d.get('class'): allk.add(d['class']); inst+=1
   else: allk.add('<unknown>')
  unique_named += len(named); unique_all += len(allk)
  b=base[repo].get((rt['file'],rt['endpoint']),set()); a=alias.get((repo,rt['file'],rt['endpoint']),set())
  tp_b+=len(named&b); fp_b+=len(b-named); fn_b+=len(named-b)
  tp_a+=len(named&a); fp_a+=len(a-named); fn_a+=len(named-a)
  tp_ba+=len(allk&b); fp_ba+=len(b-allk); fn_ba+=len(allk-b)
  tp_aa+=len(allk&a); fp_aa+=len(a-allk); fn_aa+=len(allk-a)
 rows.append({'app':app,'runtime_list_pairs':list_pairs,'runtime_unique_named':unique_named,'runtime_unique_all':unique_all,'instance_entries':inst,
  'stitched_baseline_reported_named':tp_b+fp_b,'stitched_baseline_tp_named':tp_b,'stitched_baseline_fp_named':fp_b,'stitched_baseline_fn_named':fn_b,
  'alias_reported_named':tp_a+fp_a,'alias_tp_named':tp_a,'alias_fp_named':fp_a,'alias_fn_named':fn_a,
  'stitched_baseline_tp_all':tp_ba,'stitched_baseline_fp_all':fp_ba,'stitched_baseline_fn_all':fn_ba,
  'alias_tp_all':tp_aa,'alias_fp_all':fp_aa,'alias_fn_all':fn_aa,'mechanical':'yes'})
def s(k): return sum(r[k] for r in rows)
pooled={'app':'POOLED'}
for k in rows[0]:
 if k not in {'app','mechanical'}: pooled[k]=s(k)
 pooled['mechanical']='yes'
for x in rows+[pooled]:
 for pre in ['stitched_baseline','alias']:
  for den in ['named','all']:
   tp=x[f'{pre}_tp_{den}']; fp=x[f'{pre}_fp_{den}']; fn=x[f'{pre}_fn_{den}']
   x[f'{pre}_precision_{den}']=round(tp/(tp+fp),4) if tp+fp else 0
   x[f'{pre}_recall_{den}']=round(tp/(tp+fn),4) if tp+fn else 0
with (OUT/'pair_counts.csv').open('w',newline='') as fh:
 w=csv.DictWriter(fh,fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows+[pooled])
print(json.dumps(rows+[pooled],indent=2))
