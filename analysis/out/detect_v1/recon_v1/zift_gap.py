import csv,json,collections
from pathlib import Path
ROOT=Path('.').resolve(); OUT=ROOT/'analysis/out/detect_v1'; REC=OUT/'recon_v1'
z=list(csv.DictReader((OUT/'task2_sites_zift_0.2.1.csv').open()))
a=list(csv.DictReader((OUT/'task2_sites_alias_aware.csv').open()))
alias={(r['repo'],r['file'],r['handler'],r['provider']) for r in a}
alias_files={(r['repo'],r['file']) for r in a}
zkeys=collections.Counter((r['repo'],r['file'],r['context_function'],r['provider']) for r in z)
# v0.4 route handlers
handlers=set()
for p in (ROOT/'corpus/reports_v0.4').glob('*.json'):
 d=json.loads(p.read_text()); stem=d['repo']['name']
 for f in d.get('file_details',[]):
  if f.get('is_test'): continue
  path=Path(f.get('path',''))
  try: rel=path.resolve().relative_to((ROOT/'study_repos/corpus'/stem).resolve()).as_posix()
  except Exception: continue
  for h in f.get('route_handlers',[]): handlers.add((stem,rel,h.get('name','')))
inside=sum(1 for k in zkeys if k in alias)
outside=[(k,1) for k in zkeys if k not in alias]
causes=collections.Counter(); examples=collections.defaultdict(list)
for k,c in outside:
 repo,file,ctx,prov=k; ctxkey=(repo,file,ctx)
 if prov in {'<empty>','...'}: cat='provider_empty'
 elif ctxkey not in handlers: cat='non_handler_context'
 elif (repo,file) not in alias_files: cat='file_not_in_alias'
 elif not any(r==repo and f==file and h==ctx for r,f,h,p in alias): cat='handler_not_in_alias'
 else: cat='provider_not_in_alias'
 causes[cat]+=c
 if len(examples[cat])<3: examples[cat].append(k)
summary={'zift_line_sites':len(z),'zift_handler_target_sites':len(zkeys),'duplicate_call_sites_collapsed':len(z)-len(zkeys),'inside_alias':inside,'outside_alias':sum(c for _,c in outside),'causes':dict(causes),'examples':{k:v for k,v in examples.items()}}
(REC/'zift_gap.json').write_text(json.dumps(summary,indent=2,sort_keys=True)+"\n")
print(json.dumps(summary,indent=2))
