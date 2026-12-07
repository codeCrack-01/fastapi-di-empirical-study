import argparse,csv,json,time
from pathlib import Path
import importlib.util
ROOT=Path('.').resolve(); OUT=ROOT/'analysis/out/extractor_v2/frozen_run'; V2=ROOT/'analysis/out/extractor_v2/v2_extract.py'
spec=importlib.util.spec_from_file_location('v2',V2); v2=importlib.util.module_from_spec(spec); spec.loader.exec_module(v2)
V4=ROOT/'corpus/reports_v0.4'; SRC=ROOT/'study_repos/corpus'
MARKERS=['examples/','example/','docs/','demo/','tests/','test/']
def norm(path,stem):
 try: return Path(path).resolve().relative_to((SRC/stem).resolve()).as_posix()
 except Exception:
  p=path.replace('\\','/'); return p.split('/study_repos/corpus/'+stem+'/',1)[-1] if '/study_repos/corpus/'+stem+'/' in p else p
def main():
 ap=argparse.ArgumentParser(); ap.add_argument('--mode',choices=['primary','sensitivity'],required=True); a=ap.parse_args()
 tests={}
 for p in V4.glob('*.json'):
  d=json.loads(p.read_text()); stem=d['repo']['name']; s=set()
  for f in d.get('file_details',[]):
   if f.get('is_test'): s.add(norm(f.get('path',''),stem))
  tests[stem]=s
 stats={'mode':a.mode,'repos_total':0,'repos_with_routes':0,'handlers':0,'async_handlers':0,'sync_handlers':0,'edges':0,'zero_handlers':0,'async_sync_handlers':0,'unresolved':0,'reasons':{}}
 t0=time.time(); first=[]
 for p in sorted(V4.glob('*.json')):
  d=json.loads(p.read_text()); stem=d['repo']['name']; root=SRC/stem
  if not root.exists(): continue
  stats['repos_total']+=1
  try: routes=v2.extract(root)
  except Exception:
   stats['unresolved']+=1; stats['reasons']['extract_exception']=stats['reasons'].get('extract_exception',0)+1; continue
  keep=[]
  for r in routes:
   f=r.get('file','')
   if a.mode=='primary' and any(m in f for m in MARKERS): continue
   if a.mode=='sensitivity' and f in tests.get(stem,set()): continue
   keep.append(r)
  if not keep: continue
  stats['repos_with_routes']+=1
  seen=set(); edges=set()
  for r in keep:
   key=(r.get('path'),tuple(sorted(r.get('methods',[]))),r.get('endpoint'),r.get('file'))
   if key in seen: continue
   seen.add(key); stats['handlers']+=1
   if r.get('is_async'): stats['async_handlers']+=1
   else: stats['sync_handlers']+=1
   provs=[x for x in r.get('providers',[]) if not x.get('unresolved')]
   if not provs: stats['zero_handlers']+=1
   if r.get('is_async') and any(x.get('is_async') is False for x in provs): stats['async_sync_handlers']+=1
   for x in provs: edges.add((key,x.get('qualified','')))
   if r.get('unresolved'):
    stats['unresolved']+=1; why=r.get('reason','other'); stats['reasons'][why]=stats['reasons'].get(why,0)+1
   for x in r.get('providers',[]):
    if x.get('unresolved'):
     stats['unresolved']+=1; why=x.get('reason','other'); stats['reasons'][why]=stats['reasons'].get(why,0)+1
  stats['edges']+=len(edges)
 stats['run_seconds']=round(time.time()-t0,2)
 stats['zero_dependency_share_pct']=round(100*stats['zero_handlers']/stats['handlers'],4) if stats['handlers'] else 0
 stats['async_sync_share_pct']=round(100*stats['async_sync_handlers']/stats['async_handlers'],4) if stats['async_handlers'] else 0
 (OUT/f'counts_{a.mode}.json').write_text(json.dumps(stats,indent=2,sort_keys=True)+"\n")
 print(json.dumps(stats,indent=2))
if __name__=='__main__': main()
