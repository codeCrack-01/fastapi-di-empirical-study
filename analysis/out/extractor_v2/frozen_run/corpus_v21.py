import ast,json,multiprocessing as mp,random,time
from pathlib import Path
import importlib.util
ROOT=Path('.').resolve(); OUT=ROOT/'analysis/out/extractor_v2'; V2=OUT/'v2_1_extract.py'; V4=ROOT/'corpus/reports_v0.4'; SRC=ROOT/'study_repos/corpus'
MARKERS=['examples/','example/','docs/','demo/','tests/','test/']
_v2=None
def init():
 global _v2
 spec=importlib.util.spec_from_file_location('v2',V2); _v2=importlib.util.module_from_spec(spec); spec.loader.exec_module(_v2)
def relsrc(repo,file):
 try: return (SRC/repo/file).resolve()
 except Exception: return None
def parse_file(path):
 try: return ast.parse(path.read_text(encoding='utf-8',errors='replace')),path.read_text(encoding='utf-8',errors='replace').splitlines()
 except Exception: return None,[]
def worker(args):
 mode,stem=args
 root=SRC/stem
 try: routes=_v2.extract(root)
 except Exception: return {'stem':stem,'error':1}
 if mode=='primary':
  routes=[r for r in routes if not any(m in r.get('file','') for m in MARKERS)]
 else:
  tests=set()
  d=json.loads((V4/f'{stem}.json').read_text())
  for f in d.get('file_details',[]):
   if f.get('is_test'):
    try: tests.add(Path(f.get('path','')).resolve().relative_to((SRC/stem).resolve()).as_posix())
    except Exception:
     p=f.get('path','').replace('\\','/'); tests.add(p.split('/study_repos/corpus/'+stem+'/',1)[-1] if '/study_repos/corpus/'+stem+'/' in p else p)
  routes=[r for r in routes if r.get('file','') not in tests]
 defs={}
 cache={}
 def getfile(f):
  if f not in cache:
   p=SRC/stem/f
   tree,lines=parse_file(p); cache[f]=(tree,lines)
   if tree:
    for n in ast.walk(tree):
     if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)): defs.setdefault(n.name,isinstance(n,ast.AsyncFunctionDef))
  return cache[f]
 def func_at(f,line):
  tree,lines=getfile(f)
  if not tree: return None,lines
  best=None
  for n in ast.walk(tree):
   if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.lineno==line: best=n; break
  return best,lines
 edges={}; handler_keys=set(); v2_exp=set(); base_exp=set(); base_handlers=set(); base_edges=set(); no_route=[]; hs=0; ha=0; hz=0; v2sync=0; basesync=0
 for r in routes:
  key=(stem,r.get('path'),tuple(sorted(r.get('methods',[]))),r.get('endpoint'),r.get('file'))
  if key in handler_keys: continue
  handler_keys.add(key); hs+=1
  isasync=bool(r.get('is_async')); ha+=isasync
  provs=[p for p in r.get('providers',[]) if not p.get('unresolved')]
  if not provs: hz+=1
  # v2 exposure
  if isasync and any(p.get('is_async') is False for p in provs): v2_exp.add(key); v2sync+=1
  for p in provs:
   pk=(key,p.get('qualified','')); edges.setdefault(pk,set()).add(p.get('attached','other'))
  if r.get('unresolved') and r.get('reason')=='no_route_object':
   no_route.append({'repo':stem,'file':r.get('file',''),'line':r.get('line',0),'path':r.get('path',''),'methods':r.get('methods',[]),'endpoint':r.get('endpoint','')})
  # clean baseline on same route handler function
  fn,lines=func_at(r.get('file',''),r.get('line',0))
  if fn:
   args=list(fn.args.posonlyargs)+list(fn.args.args); defaults=list(fn.args.defaults); off=len(args)-len(defaults); pairs=[]
   for i,a in enumerate(args): pairs.append((a,defaults[i-off] if 0<=i-off<len(defaults) else None))
   for a,d in zip(fn.args.kwonlyargs,fn.args.kw_defaults): pairs.append((a,d))
   deps=[]
   for a,d in pairs:
    if isinstance(d,ast.Call) and isinstance(d.func,ast.Name) and d.func.id in {'Depends','Security'} and d.args and isinstance(d.args[0],ast.Name):
     deps.append(d.args[0].id)
   if deps: base_handlers.add(key)
   for name in deps:
    base_edges.add((key,name))
    if isasync and defs.get(name) is False: base_exp.add(key); basesync+=1
 direct={'default_param','inline_annotated','alias_annotated','route_decorator','add_api_route'}
 inherited={'router','include_router','app'}
 split={'direct':0,'inherited':0,'transitive':0,'other':0}
 for k,atts in edges.items():
  if atts&direct: split['direct']+=1
  elif atts&inherited: split['inherited']+=1
  elif 'transitive' in atts: split['transitive']+=1
  else: split['other']+=1
 return {'stem':stem,'error':0,'handlers':hs,'async':ha,'zero':hz,'v2sync':v2sync,'edges':len(edges),'split':split,'base_handlers':len(base_handlers),'base_edges':len(base_edges),'basesync':basesync,'v2_exp':[str(k) for k in v2_exp],'base_exp':[str(k) for k in base_exp],'no_route':no_route}
def main():
 import argparse
 ap=argparse.ArgumentParser(); ap.add_argument('--mode',choices=['primary','sensitivity'],required=True); args=ap.parse_args()
 stems=[p.stem for p in sorted(V4.glob('*.json'))]
 t=time.time()
 with mp.get_context('fork').Pool(8,initializer=init) as pool: parts=pool.map(worker,[(args.mode,s) for s in stems],chunksize=2)
 el=round(time.time()-t,2)
 agg={'handlers':0,'async':0,'zero':0,'v2sync':0,'base_handlers':0,'base_edges':0,'basesync':0,'extract_errors':0,'edges':0}
 split={'direct':0,'inherited':0,'transitive':0,'other':0}; v2_exp=set(); base_exp=set(); no=[]
 for p in parts:
  if p.get('error'): agg['extract_errors']+=1; continue
  for k in ['handlers','async','zero','v2sync','base_handlers','base_edges','basesync','edges']: agg[k]+=p[k]
  for k,v in p['split'].items(): split[k]+=v
  v2_exp.update(p['v2_exp']); base_exp.update(p['base_exp']); no+=p['no_route']
 out={'mode':args.mode,'run_seconds':el,'handlers':agg['handlers'],'async_handlers':agg['async'],'sync_handlers':agg['handlers']-agg['async'],'edges':agg['edges'],'split':split,'zero_handlers':agg['zero'],'zero_pct':round(100*agg['zero']/agg['handlers'],4) if agg['handlers'] else 0,'v2_async_sync':len(v2_exp),'v2_async_sync_pct':round(100*len(v2_exp)/agg['async'],4) if agg['async'] else 0,'baseline_handlers_with_dep':agg['base_handlers'],'baseline_edges':agg['base_edges'],'baseline_async_sync':len(base_exp),'baseline_async_sync_pct':round(100*len(base_exp)/agg['async'],4) if agg['async'] else 0,'v2_not_baseline':len(v2_exp-base_exp),'v2_not_baseline_pct':round(100*len(v2_exp-base_exp)/len(v2_exp),4) if v2_exp else 0,'no_route_object':len(no),'no_route_repos':len({x['repo'] for x in no}),'no_route_examples':no}
 rng=random.Random(42); rng.shuffle(no); out['no_route_10']=no[:10]
 (OUT/f'counts_v21_{args.mode}.json').write_text(json.dumps(out,indent=2))
 print(json.dumps({k:v for k,v in out.items() if k not in {'no_route_examples'}},indent=2))
if __name__=='__main__': main()
