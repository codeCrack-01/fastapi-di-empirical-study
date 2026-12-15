import csv,json,re
from pathlib import Path
ROOT=Path('.').resolve(); REC=ROOT/'analysis/out/detect_v1/recon_v1'; T1V2=ROOT/'analysis/out/detect_v1/task1_v2'; T1=ROOT/'analysis/out/detect_v1/task1'
rows=[]
for r in json.load(open(T1V2/'run_results.json')):
 rows.append({'app':r['repo'],'route_key':r['repo'],'cohort':'sample30','status':r['status'],'minutes':r['minutes'],'detail':r.get('detail','')})
for app,repo in [('vstorm','vstorm-co__pydantic-ai-backend'),('azure','Azure-Samples__chat-with-your-data-solution-accelerator'),('ciiceronee','Ciiceronee__Ciiceronee'),('johnson','johnsonhk88__AI-Bank-Statement-Document-Automation-By-LLM-And-Personal-Finanical-Analysis-Prediction')]:
 p=T1/f'{app}_result.json'
 if p.exists():
  d=json.load(open(p)); st='imported' if d.get('import',{}).get('rc')==0 else ('skipped: install' if d.get('install',{}).get('rc')!=0 else 'skipped: import')
  rows.append({'app':repo,'route_key':app,'cohort':'known4','status':st,'minutes':round((d.get('install',{}).get('seconds',0)+d.get('import',{}).get('seconds',0))/60,2),'detail':d.get('install',{}).get('tail','')})
 else:
  rows.append({'app':repo,'route_key':app,'cohort':'known4','status':'skipped: install','minutes':30,'detail':'install timeout'})
def errclass(detail):
 for pat in ['ModuleNotFoundError','AttributeError','ImportError','TypeError','ValueError','RuntimeError','SyntaxError','KeyError']:
  if pat in detail: return pat
 return 'other'
for r in rows:
 if r['status']=='imported': r['imported']='yes'
 else: r['imported']='no'
 if r['status']=='skipped: install':
  r['install_failure']='timeout' if (r['minutes']>=9.9 or 'TIMEOUT' in r['detail'] or 'timeout' in r['detail'].lower()) else 'error'
 else: r['install_failure']=''
 if r['status']=='skipped: import': r['import_failure']=errclass(r['detail'])
 else: r['import_failure']=''
 r['mechanical']='yes'
# runtime pairs from routes
pairs={}
for p in (T1V2/'routes').glob('*.json'):
 d=json.loads(p.read_text()); pairs[p.stem]=sum(len(x['dependencies']) for x in d['routes'])
for r in rows: r['runtime_pairs']=pairs.get(r.get('route_key',r['app']),0)
# write per-app
fields=['app','cohort','status','imported','runtime_pairs','install_failure','import_failure','minutes','mechanical']
with (REC/'import_status.csv').open('w',newline='') as fh:
 w=csv.DictWriter(fh,fieldnames=fields,extrasaction='ignore'); w.writeheader(); w.writerows(rows)
def summary(cohort):
 sel=[r for r in rows if cohort=='all' or r['cohort']==cohort]
 return {
  'cohort':cohort,'attempted':len(sel),'imported':sum(1 for r in sel if r['imported']=='yes'),
  'imported_ge1_pair':sum(1 for r in sel if r['imported']=='yes' and r['runtime_pairs']>0),
  'install_timeout':sum(1 for r in sel if r['install_failure']=='timeout'),
  'install_error':sum(1 for r in sel if r['install_failure']=='error'),
  'import_failure':sum(1 for r in sel if r['import_failure']),
  'import_error_classes':';'.join(f'{k}={sum(1 for r in sel if r["import_failure"]==k)}' for k in sorted({r['import_failure'] for r in sel if r['import_failure']})),
  'install_budget':'600s sample; 1800s ciiceronee/azure; 1200s johnson',
  'import_budget':'120s sample; 1800s known apps',
  'mechanical':'yes'}
summ=[summary('sample30'),summary('known4'),summary('all')]
# distinct apps: Azure is in both sample30 and known4
distinct={r['app']:r for r in rows}
distinct_rows=list(distinct.values())
summ.append({'cohort':'all_distinct','attempted':len(distinct_rows),'imported':sum(1 for r in distinct_rows if r['imported']=='yes'),
 'imported_ge1_pair':sum(1 for r in distinct_rows if r['imported']=='yes' and r['runtime_pairs']>0),
 'install_timeout':sum(1 for r in distinct_rows if r['install_failure']=='timeout'),
 'install_error':sum(1 for r in distinct_rows if r['install_failure']=='error'),
 'import_failure':sum(1 for r in distinct_rows if r['import_failure']),
 'import_error_classes':';'.join(f'{k}={sum(1 for r in distinct_rows if r["import_failure"]==k)}' for k in sorted({r['import_failure'] for r in distinct_rows if r['import_failure']})),
 'install_budget':'600s sample; 1800s ciiceronee/azure; 1200s johnson','import_budget':'120s sample; 1800s known apps','mechanical':'yes'})
with (REC/'import_success.csv').open('w',newline='') as fh:
 w=csv.DictWriter(fh,fieldnames=list(summ[0].keys())); w.writeheader(); w.writerows(summ)
print(json.dumps(summ,indent=2))
