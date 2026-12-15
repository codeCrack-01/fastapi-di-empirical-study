import csv,json,collections
from pathlib import Path
OUT=Path('analysis/out/detect_v1/task1_v2')
routes=json.load(open('analysis/out/detect_v1/task1/vstorm_routes.json'))['routes']
alias=collections.defaultdict(set)
for r in csv.DictReader(open('analysis/out/detect_v1/task3_sites_full.csv')):
 if r['repo']=='vstorm-co__pydantic-ai-backend': alias[(r['file'],r['handler'])].add(r['provider'])
diag=[]; miss=[]
for rt in routes:
 a=alias.get((rt['file'],rt['endpoint']),set())
 for d in rt['dependencies']:
  diag.append({'route':rt['path'],'methods':';'.join(rt['methods']),'handler':rt['endpoint'],'file':rt['file'],'runtime_dep':d['name'],'runtime_qualified':d['qualified'],'runtime_module':d['module'],'runtime_class':d.get('class',''),'extractor_alias_set':';'.join(sorted(a)),'match':'yes' if d['name'] in a else 'no'})
  if d['name'] not in a:
   cat='include_router_dependencies' if d['name'] in {'_require_service_token','_service_of'} else 'other'
   miss.append({'route':rt['path'],'handler':rt['endpoint'],'file':rt['file'],'provider':d['name'],'runtime_qualified':d['qualified'],'mechanical_category':cat,'human_reason':''})
with (OUT/'vstorm_key_diagnosis.csv').open('w',newline='') as fh:
 w=csv.DictWriter(fh,fieldnames=list(diag[0].keys())); w.writeheader(); w.writerows(diag[:10])
with (OUT/'vstorm_misses.csv').open('w',newline='') as fh:
 w=csv.DictWriter(fh,fieldnames=list(miss[0].keys())); w.writeheader(); w.writerows(miss)
print('diag',len(diag),'miss',len(miss),collections.Counter(m['mechanical_category'] for m in miss))
