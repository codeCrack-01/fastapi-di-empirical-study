import argparse, inspect, json, sys
from pathlib import Path
from fastapi.routing import APIRoute

def rec(fn):
    if inspect.isclass(fn):
        cls=fn; kind='class'
        try: src=inspect.getsourcefile(cls); line=inspect.getsourcelines(cls)[1]
        except Exception: src=''; line=0
        return {'name':cls.__name__,'qualified':f'{cls.__module__}.{cls.__qualname__}','module':cls.__module__,'kind':kind,'file':src or '','line':line}
    if not inspect.isfunction(fn) and not inspect.ismethod(fn) and callable(fn):
        cls=type(fn); kind='instance'
        try: src=inspect.getsourcefile(cls); line=inspect.getsourcelines(cls)[1]
        except Exception: src=''; line=0
        return {'name':cls.__name__,'qualified':f'{cls.__module__}.{cls.__qualname__}','module':cls.__module__,'kind':kind,'file':src or '','line':line}
    try: src=inspect.getsourcefile(fn) or ''
    except Exception: src=''
    line=getattr(getattr(fn,'__code__',None),'co_firstlineno',0)
    return {'name':getattr(fn,'__name__',''),'qualified':f'{getattr(fn,"__module__","")}.{getattr(fn,"__qualname__","")}','module':getattr(fn,'__module__',''),'kind':'function','file':src,'line':line}

def unwrap(d):
    return getattr(d,'dependency',d)

def dep_records(deps):
    "Record FastAPI Depends/Security declarations and their sub-dependencies."
    from fastapi.dependencies.utils import get_dependant
    out=[]; seen=set()
    def add(fn):
        if fn is None: return
        key=(getattr(fn,'__module__',''),getattr(fn,'__qualname__',getattr(fn,'__name__','')))
        if key in seen: return
        seen.add(key); out.append(rec(fn))
        try: dd=get_dependant(path="",call=fn)
        except Exception: return
        for sub in dd.dependencies:
            add(getattr(sub,'call',None))
    for d in deps:
        add(getattr(d,'dependency',None))
    return out

def dependant_records(deps):
    "Record Dependant nodes (objects with .call) recursively."
    out=[]; stack=list(deps); seen=set()
    while stack:
        d=stack.pop()
        if id(d) in seen: continue
        seen.add(id(d))
        fn=getattr(d,'call',None)
        if fn is not None: out.append(rec(fn))
        stack.extend(getattr(d,'dependencies',[]) or [])
    return out

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--dir',required=True); ap.add_argument('--out',required=True); args=ap.parse_args()
    d=Path(args.dir).resolve(); sys.path.insert(0,str(d))
    mod=__import__('app')
    app=getattr(mod,'app',None)
    if app is None and hasattr(mod,'create_app'): app=mod.create_app()
    routes=[]
    def walk(rs,prefix,inherited):
        for r in rs:
            if isinstance(r,APIRoute):
                ep=r.endpoint
                try: src=inspect.getsourcefile(ep) or ''
                except Exception: src=''
                if not src or not Path(src).resolve().is_relative_to(d): continue
                deps=list(inherited)+dependant_records(r.dependant.dependencies)
                routes.append({'path':prefix+r.path,'methods':sorted(r.methods or []),'endpoint':getattr(ep,'__name__',''),'file':str(Path(src).resolve().relative_to(d)),'line':getattr(getattr(ep,'__code__',None),'co_firstlineno',0),'dependencies':deps})
            elif type(r).__name__=='_IncludedRouter':
                ctx=r.include_context
                child=list(inherited)+dep_records(getattr(ctx,'dependencies',[]) or [])
                rtr=r.original_router
                child=list(child)+dep_records(getattr(rtr,'dependencies',[]) or [])
                walk(rtr.routes,prefix+(getattr(ctx,'prefix','') or ''),child)
    app_deps=dep_records(getattr(app,'dependencies',[]) or [])
    walk(app.routes,'',app_deps)
    routes.sort(key=lambda x:(x['path'],','.join(x['methods']),x['endpoint']))
    Path(args.out).write_text(json.dumps({'routes':routes},indent=2)+"\n")
    print(json.dumps({'dir':d.name,'routes':len(routes)}))
if __name__=='__main__': main()
