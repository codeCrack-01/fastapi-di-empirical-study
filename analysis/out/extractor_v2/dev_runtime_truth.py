import argparse,inspect,json,sys
from pathlib import Path
from fastapi.routing import APIRoute
def rec(fn):
 if inspect.isclass(fn):
  c=fn; kind='class'
  try: f=inspect.getsourcefile(c); l=inspect.getsourcelines(c)[1]
  except Exception: f=''; l=0
  return {'name':c.__name__,'qualified':f'{c.__module__}.{c.__qualname__}','kind':kind,'file':f or '','line':l}
 if not inspect.isfunction(fn) and not inspect.ismethod(fn) and callable(fn):
  c=type(fn); kind='instance'
  try: f=inspect.getsourcefile(c); l=inspect.getsourcelines(c)[1]
  except Exception: f=''; l=0
  return {'name':c.__name__,'qualified':f'{c.__module__}.{c.__qualname__}','kind':kind,'file':f or '','line':l}
 try: f=inspect.getsourcefile(fn) or ''
 except Exception: f=''
 return {'name':getattr(fn,'__name__',''),'qualified':f'{getattr(fn,"__module__","")}.{getattr(fn,"__qualname__","")}','kind':'function','file':f,'line':getattr(getattr(fn,'__code__',None),'co_firstlineno',0)}
def deps_decl(ds):
 from fastapi.dependencies.utils import get_dependant
 out=[]; seen=set()
 def add(fn):
  if fn is None: return
  key=(getattr(fn,'__module__',''),getattr(fn,'__qualname__',getattr(fn,'__name__','')))
  if key in seen: return
  seen.add(key); out.append(rec(fn))
  try: dd=get_dependant(path="",call=fn)
  except Exception: return
  for sub in dd.dependencies: add(getattr(sub,'call',None))
 for d in ds: add(getattr(d,'dependency',None))
 return out
def deps_tree(ds):
 out=[]; stack=list(ds); seen=set()
 while stack:
  d=stack.pop()
  if id(d) in seen: continue
  seen.add(id(d))
  c=getattr(d,'call',None)
  if c is not None: out.append(rec(c))
  stack.extend(getattr(d,'dependencies',[]) or [])
 return out
def main():
 ap=argparse.ArgumentParser(); ap.add_argument('--app',required=True); ap.add_argument('--repo',required=True); ap.add_argument('--out',required=True); a=ap.parse_args()
 repo=Path(a.repo).resolve(); sys.path.insert(0,str(repo))
 if a.app=='vstorm':
  sys.path.insert(0,str(repo/'src')); from pydantic_ai_backends.remote.server import SandboxdConfig,create_app; app=create_app(SandboxdConfig(token='bench-token',runtimes={'python':'python:3.12-slim'},default_runtime='python'))
 elif a.app=='azure':
  sys.path.insert(0,str(repo/'src')); from backend.app import app
 elif a.app=='schniggie':
  sys.path.insert(0,str(repo/'src')); from openapi_anything.gateway.main import create_app; app=create_app()
 else: raise SystemExit('app')
 routes=[]
 def walk(rs,prefix,inherited):
  for r in rs:
   if isinstance(r,APIRoute):
    ep=r.endpoint
    try: src=inspect.getsourcefile(ep) or ''
    except Exception: src=''
    if not src or not Path(src).resolve().is_relative_to(repo): continue
    routes.append({'path':prefix+r.path,'methods':sorted(r.methods or []),'endpoint':getattr(ep,'__name__',''),'file':str(Path(src).resolve().relative_to(repo)),'line':getattr(getattr(ep,'__code__',None),'co_firstlineno',0),'dependencies':inherited+deps_tree(r.dependant.dependencies)})
   elif type(r).__name__=='_IncludedRouter':
    ctx=r.include_context; child=inherited+deps_decl(getattr(ctx,'dependencies',[]) or [])
    rtr=r.original_router; child=child+deps_decl(getattr(rtr,'dependencies',[]) or [])
    walk(rtr.routes,prefix+(getattr(ctx,'prefix','') or ''),child)
 walk(app.routes,'',deps_decl(getattr(app,'dependencies',[]) or []))
 routes.sort(key=lambda x:(x['path'],','.join(x['methods']),x['endpoint']))
 Path(a.out).write_text(json.dumps({'routes':routes},indent=2))
 print(json.dumps({'app':a.app,'routes':len(routes)}))
if __name__=='__main__': main()
