import json,importlib.util
from pathlib import Path
ROOT=Path('analysis/out/extractor_v2')
spec=importlib.util.spec_from_file_location('v2',ROOT/'v2_1_extract.py'); v2=importlib.util.module_from_spec(spec); spec.loader.exec_module(v2)
apps=ROOT/'synthetic/apps'; truth=ROOT/'synthetic/truth'
rows=[]
for d in sorted(apps.iterdir()):
 if not d.is_dir(): continue
 t=json.loads((truth/f'{d.name}.json').read_text())['routes']
 try: got=v2.extract(d)
 except Exception as e:
  rows.append({'app':d.name,'status':'error','diff':repr(e)}); continue
 def key(r): return (r.get('app_path',r['path']),tuple(sorted(r.get('methods',[]))))
 T={key(r):{p['qualified'].split('.')[-1] for p in r['dependencies']} for r in t}
 G={key(r):{p['qualified'].split('.')[-1] for p in r['providers']} for r in got}
 diffs=[]
 for k in sorted(set(T)|set(G)):
  if T.get(k)!=G.get(k): diffs.append({'route':k,'truth':sorted(T.get(k,set())),'v2':sorted(G.get(k,set()))})
 status='pass' if not diffs else 'fail'
 if diffs and d.name in {'31_loop_routes','32_getattr_route'} and any(x.get('unresolved') for x in got): status='expected_unresolved'
 rows.append({'app':d.name,'status':status,'truth_routes':len(T),'v2_routes':len(G),'diffs':diffs})
ROOT.joinpath('synthetic/results_v21.json').write_text(json.dumps(rows,indent=2))
print(json.dumps({'pass':sum(1 for r in rows if r['status']=='pass'),'fail':sum(1 for r in rows if r['status']=='fail'),'error':sum(1 for r in rows if r['status']=='error'),'expected_unresolved':sum(1 for r in rows if r['status']=='expected_unresolved')},indent=2))
for r in rows:
 if r['status']!='pass': print(r['app'],r['status'],r.get('diffs',r.get('diff')))
