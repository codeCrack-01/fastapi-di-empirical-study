import argparse,json,multiprocessing as mp,time
from pathlib import Path
import importlib.util
ROOT=Path('.').resolve(); OUT=ROOT/'analysis/out/extractor_v2/frozen_run'; V2=ROOT/'analysis/out/extractor_v2/v2_extract.py'; V4=ROOT/'corpus/reports_v0.4'; SRC=ROOT/'study_repos/corpus'
MARKERS=['examples/','example/','docs/','demo/','tests/','test/']
_v2=None
def init():
 global _v2
 spec=importlib.util.spec_from_file_location('v2',V2); _v2=importlib.util.module_from_spec(spec); spec.loader.exec_module(_v2)
def norm(path,stem):
 try: return Path(path).resolve().relative_to((SRC/stem).resolve()).as_posix()
 except Exception:
  p=path.replace('\\','/'); return p.split('/study_repos/corpus/'+stem+'/',1)[-1] if '/study_repos/corpus/'+stem+'/' in p else p
def worker(args):
 mode,stem=args
 p=V4/f'{stem}.json'; d=json.loads(p.read_text()); tests=set()
 for f in d.get('file_details',[]):
  if f.get('is_test'): tests.add(norm(f.get('path',''),stem))
 root=SRC/stem
 if not root.exists(): return {'repos_total':1,'repos_with_routes':0,'handlers':0,'async_handlers':0,'sync_handlers':0,'edges':0,'zero_handlers':0,'async_sync_handlers':0,'unresolved':0,'reasons':{}}
 try: routes=_v2.extract(root)
 except Exception: return {'repos_total':1,'repos_with_routes':0,'handlers':0,'async_handlers':0,'sync_handlers':0,'edges':0,'zero_handlers':0,'async_sync_handlers':0,'unresolved':1,'reasons':{'extract_exception':1}}
 keep=[]
 for r in routes:
  f=r.get('file','')
  if mode=='primary' and any(m in f for m in MARKERS): continue
  if mode=='sensitivity' and f in tests: continue
  keep.append(r)
 st={'repos_total':1,'repos_with_routes':0,'handlers':0,'async_handlers':0,'sync_handlers':0,'edges':0,'zero_handlers':0,'async_sync_handlers':0,'unresolved':0,'reasons':{}}
 if not keep: return st
 st['repos_with_routes']=1; seen=set(); edges=set()
 for r in keep:
  key=(r.get('path'),tuple(sorted(r.get('methods',[]))),r.get('endpoint'),r.get('file'))
  if key in seen: continue
  seen.add(key); st['handlers']+=1
  if r.get('is_async'): st['async_handlers']+=1
  else: st['sync_handlers']+=1
  provs=[x for x in r.get('providers',[]) if not x.get('unresolved')]
  if not provs: st['zero_handlers']+=1
  if r.get('is_async') and any(x.get('is_async') is False for x in provs): st['async_sync_handlers']+=1
  for x in provs: edges.add((key,x.get('qualified','')))
  if r.get('unresolved'):
   st['unresolved']+=1; why=r.get('reason','other'); st['reasons'][why]=st['reasons'].get(why,0)+1
  for x in r.get('providers',[]):
   if x.get('unresolved'):
    st['unresolved']+=1; why=x.get('reason','other'); st['reasons'][why]=st['reasons'].get(why,0)+1
 st['edges']=len(edges); return st
def main():
 ap=argparse.ArgumentParser(); ap.add_argument('--mode',choices=['primary','sensitivity'],required=True); ap.add_argument('--workers',type=int,default=8); a=ap.parse_args()
 stems=[p.stem for p in sorted(V4.glob('*.json'))]
 t=time.time()
 with mp.get_context('fork').Pool(a.workers,initializer=init) as pool:
  parts=pool.map(worker,[(a.mode,s) for s in stems],chunksize=2)
 st={'mode':a.mode,'repos_total':0,'repos_with_routes':0,'handlers':0,'async_handlers':0,'sync_handlers':0,'edges':0,'zero_handlers':0,'async_sync_handlers':0,'unresolved':0,'reasons':{}}
 for x in parts:
  for k in ['repos_total','repos_with_routes','handlers','async_handlers','sync_handlers','edges','zero_handlers','async_sync_handlers','unresolved']: st[k]+=x[k]
  for k,v in x['reasons'].items(): st['reasons'][k]=st['reasons'].get(k,0)+v
 st['run_seconds']=round(time.time()-t,2)
 st['zero_dependency_share_pct']=round(100*st['zero_handlers']/st['handlers'],4) if st['handlers'] else 0
 st['async_sync_share_pct']=round(100*st['async_sync_handlers']/st['async_handlers'],4) if st['async_handlers'] else 0
 (OUT/f'counts_{a.mode}.json').write_text(json.dumps(st,indent=2,sort_keys=True)+"\n")
 print(json.dumps(st,indent=2))
if __name__=='__main__': main()
