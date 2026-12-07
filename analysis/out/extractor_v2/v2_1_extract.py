"""Extractor v2: static FastAPI route dependency sets.

No runtime imports. Works on a repository root and writes JSON.
"""
from __future__ import annotations
import argparse, ast, json
from collections import defaultdict, deque
from pathlib import Path

ROUTES={'get','post','put','patch','delete','options','head','api_route','route','websocket'}
DI={'Depends','Security'}
SKIP={'.git','.venv','venv','__pycache__','node_modules','tests','test','.tox','dist','build'}

class Module:
    def __init__(self, rel, name, tree):
        self.rel=rel; self.name=name; self.tree=tree
        self.imports={}; self.froms={}; self.assigns={}; self.funcs={}; self.classes={}
        self.all_assigns={}; self.all_funcs={}; self.all_classes={}
    def qual(self, name): return f'{self.name}.{name}' if self.name else name

def modname(rel):
    m=rel[:-3].replace('/','.')
    if m.endswith('.__init__'): m=m[:-9]
    return m

def parse(root):
    mods={}
    for p in sorted(root.rglob('*.py')):
        if any(x in p.parts for x in SKIP): continue
        rel=p.relative_to(root).as_posix()
        try: tree=ast.parse(p.read_text(encoding='utf-8',errors='replace'))
        except SyntaxError: continue
        m=Module(rel,modname(rel),tree)
        for n in ast.walk(tree):
            if isinstance(n,ast.Import):
                for a in n.names:
                    local=a.asname or a.name.split('.')[0]
                    m.imports[local]=a.name
            elif isinstance(n,ast.ImportFrom):
                base=n.module or ''
                for a in n.names:
                    local=a.asname or a.name
                    m.froms[local]=(base,a.name)
        for n in tree.body:
            if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)):
                m.funcs[n.name]=n; m.all_funcs[n.name]=n
            elif isinstance(n,ast.ClassDef):
                m.classes[n.name]=n; m.all_classes[n.name]=n
                for b in n.body:
                    if isinstance(b,(ast.FunctionDef,ast.AsyncFunctionDef)): m.all_funcs[f'{n.name}.{b.name}']=b
            elif isinstance(n,(ast.Assign,ast.AnnAssign)):
                val=n.value; targets=n.targets if isinstance(n,ast.Assign) else [n.target]
                if val is not None:
                    for t in targets:
                        if isinstance(t,ast.Name): m.assigns[t.id]=val; m.all_assigns[t.id]=val
        # nested factory defs
        for n in ast.walk(tree):
            if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name not in m.funcs:
                m.all_funcs[n.name]=n
            if isinstance(n,ast.ClassDef) and n.name not in m.classes:
                m.all_classes[n.name]=n
        mods[rel]=m
    return mods

def call_name(expr):
    if isinstance(expr,ast.Name): return expr.id
    if isinstance(expr,ast.Attribute):
        b=call_name(expr.value); return f'{b}.{expr.attr}' if b else expr.attr
    if isinstance(expr,ast.Call): return call_name(expr.func)
    return ''

def dotted(expr):
    if isinstance(expr,ast.Name): return expr.id
    if isinstance(expr,ast.Attribute):
        b=dotted(expr.value); return f'{b}.{expr.attr}' if b else expr.attr
    return ''

class Resolver:
    def __init__(self,mods):
        self.mods=mods
        self.by_name={m.name:m for m in mods.values()}
    def find_mod(self,name):
        if name in self.by_name: return self.by_name[name]
        for m in self.mods.values():
            if m.name.endswith('.'+name): return m
        return None
    def mod_for(self,name,mod):
        if name in mod.imports: return self.mods.get(mod.imports[name].replace('.','/')+'.py') or self.mods.get(mod.imports[name].replace('.','/')+'/__init__.py')
        if name in mod.froms:
            base,_=mod.froms[name]; return self.mods.get(base.replace('.','/')+'.py') or self.mods.get(base.replace('.','/')+'/__init__.py')
        return None
    def resolve_name(self,name,mod):
        # local assignment
        if name in mod.assigns: return {'expr':mod.assigns[name],'mod':mod,'kind':'assign','name':name}
        if name in mod.funcs: return {'expr':mod.funcs[name],'mod':mod,'kind':'function','name':name,'node':mod.funcs[name]}
        if name in mod.classes: return {'expr':mod.classes[name],'mod':mod,'kind':'class','name':name,'node':mod.classes[name]}
        if name in mod.froms:
            base,orig=mod.froms[name]
            tm=self.find_mod(base)
            if tm:
                if orig in tm.funcs: return {'expr':tm.funcs[orig],'mod':tm,'kind':'function','name':orig,'node':tm.funcs[orig]}
                if orig in tm.classes: return {'expr':tm.classes[orig],'mod':tm,'kind':'class','name':orig,'node':tm.classes[orig]}
                if orig in tm.assigns: return {'expr':tm.assigns[orig],'mod':tm,'kind':'assign','name':orig,'orig':orig}
            return {'expr':None,'mod':None,'kind':'external','name':orig,'external':f'{base}.{orig}' if base else orig}
        if name in mod.imports:
            return {'expr':None,'mod':None,'kind':'external_module','name':name,'external':mod.imports[name]}
        return {'expr':None,'mod':None,'kind':'unresolved','name':name,'external':''}

def provider_from_expr(expr,mod,res,seen=None):
    seen=seen or set()
    if expr is None: return None
    if isinstance(expr,ast.Name):
        r=res.resolve_name(expr.id,mod)
        if r['kind'] in {'function','class'}:
            n=r['node']; return {'qualified':r['mod'].qual(r['name']),'file':r['mod'].rel,'line':n.lineno,'kind':r['kind'],'node':n,'mod':r['mod'],'name':r['name'],'is_async':isinstance(n,ast.AsyncFunctionDef) if r['kind']=='function' else None}
        if r['kind']=='assign':
            return provider_from_expr(r['expr'],r['mod'],res,seen)
        if r['kind']=='external':
            return {'qualified':r['external'],'file':'<external>','line':0,'kind':'external','node':None,'mod':None,'name':r['name']}
        return {'qualified':expr.id,'file':'<unresolved>','line':0,'kind':'unresolved','node':None,'mod':None,'name':expr.id}
    if isinstance(expr,ast.Attribute):
        return {'qualified':dotted(expr),'file':'<external>','line':0,'kind':'external','node':None,'mod':None,'name':expr.attr}
    if isinstance(expr,ast.Call):
        # class instance / factory
        r=res.resolve_name(call_name(expr.func),mod)
        if r['kind']=='class':
            n=r['node']; return {'qualified':r['mod'].qual(r['name']),'file':r['mod'].rel,'line':n.lineno,'kind':'instance','node':n,'mod':r['mod'],'name':r['name'],'is_async':None}
        if r['kind']=='external':
            return {'qualified':r['external'],'file':'<external>','line':0,'kind':'instance','node':None,'mod':None,'name':r['name']}
        return {'qualified':dotted(expr),'file':'<unresolved>','line':0,'kind':'unresolved','node':None,'mod':None,'name':''}
    return None

def is_di_call(call,mod,res):
    fn=call_name(call.func)
    if not fn: return False
    last=fn.split('.')[-1]
    if last not in DI: return False
    # fastapi module or imported/callable
    if fn in {'Depends','Security'}: return True
    if fn in mod.froms and mod.froms[fn][1] in DI: return True
    if fn in mod.imports: return False
    if fn.startswith('fastapi.') or fn.startswith('f.'): return True
    return last in DI

def annotation_providers(ann,mod,res,seen=None,attached='inline_annotated'):
    out=[]
    if ann is None: return out
    if isinstance(ann,ast.Subscript):
        base=call_name(ann.value)
        if base.split('.')[-1]=='Annotated':
            els=ann.slice.elts if isinstance(ann.slice,ast.Tuple) else [ann.slice]
            for el in els[1:]:
                if isinstance(el,ast.Call) and is_di_call(el,mod,res):
                    p=provider_from_expr(el.args[0] if el.args else None,mod,res)
                    if p: p['attached']=attached; out.append(p)
        return out
    if isinstance(ann,ast.Name):
        r=res.resolve_name(ann.id,mod)
        if r['kind']=='assign':
            return annotation_providers(r['expr'],r['mod'],res,seen,attached='alias_annotated')
    return out

def signature_providers(fn,mod,res):
    out=[]; args=list(fn.args.posonlyargs)+list(fn.args.args); defaults=list(fn.args.defaults); off=len(args)-len(defaults)
    pairs=[]
    for i,a in enumerate(args): pairs.append((a,defaults[i-off] if 0<=i-off<len(defaults) else None))
    for a,d in zip(fn.args.kwonlyargs,fn.args.kw_defaults): pairs.append((a,d))
    for a,d in pairs:
        if isinstance(d,ast.Call) and is_di_call(d,mod,res):
            p=provider_from_expr(d.args[0] if d.args else None,mod,res)
            if p: p['attached']='default_param'; out.append(p)
        for p in annotation_providers(a.annotation,mod,res): out.append(p)
    return out

def dep_list(expr,mod,res,attached):
    out=[]
    if not isinstance(expr,(ast.List,ast.Tuple)): return out
    for el in expr.elts:
        if isinstance(el,ast.Call) and is_di_call(el,mod,res):
            p=provider_from_expr(el.args[0] if el.args else None,mod,res)
            if p: p['attached']=attached; out.append(p)
        elif isinstance(el,ast.Name):
            r=res.resolve_name(el.id,mod)
            if r['kind']=='assign' and isinstance(r['expr'],ast.Call) and is_di_call(r['expr'],r['mod'],res):
                p=provider_from_expr(r['expr'].args[0] if r['expr'].args else None,r['mod'],res)
                if p: p['attached']=attached; out.append(p)
    return out

def kw(expr,name):
    for k in expr.keywords:
        if k.arg==name: return k.value
    return None

def resolve_include_child(child,mod,res):
    """Return (router node name, module rel) for an include_router child."""
    if isinstance(child,ast.Name):
        if child.id in mod.froms:
            base,orig=mod.froms[child.id]
            tm=res.find_mod(f'{base}.{orig}') or res.find_mod(orig) or res.find_mod(base)
            if tm: return orig,tm.rel
        if child.id in mod.imports:
            tm=res.find_mod(mod.imports[child.id])
            if tm: return 'router',tm.rel
        return child.id,None
    parts=[]; cur=child
    while isinstance(cur,ast.Attribute):
        parts.append(cur.attr); cur=cur.value
    if isinstance(cur,ast.Name):
        nm=cur.id
        if nm in mod.froms:
            base,orig=mod.froms[nm]
            tm=res.find_mod(f'{base}.{orig}') or res.find_mod(orig) or res.find_mod(base)
            if tm: return parts[0],tm.rel
        if nm in mod.imports:
            tm=res.find_mod(mod.imports[nm])
            if tm: return parts[0],tm.rel
        chain='.'.join([nm]+list(reversed(parts[:-1])))
        tm=res.find_mod(chain)
        if tm: return parts[0],tm.rel
    return (parts[0] if parts else ''),None

def extract(root):
    mods=parse(root); res=Resolver(mods)
    # collect app/router assignments and includes
    nodes={}  # (rel,name)->{'kind':app/router,'prefix','deps','mod'}
    includes=[]  # (parent_key, child_key, prefix, deps, rel)
    routes=[]
    for rel,m in mods.items():
        for n in ast.walk(m.tree):
            if not isinstance(n,(ast.Assign,ast.AnnAssign)) or n.value is None: continue
            val=n.value
            targets=n.targets if isinstance(n,ast.Assign) else [n.target]
            if not (isinstance(val,ast.Call) and call_name(val.func).split('.')[-1] in {'FastAPI','APIRouter'}): continue
            for tgt in targets:
                if not isinstance(tgt,ast.Name): continue
                name=tgt.id
                kind='app' if call_name(val.func).split('.')[-1]=='FastAPI' else 'router'
                pre=kw(val,'prefix'); pre=pre.value if isinstance(pre,ast.Constant) and isinstance(pre.value,str) else ''
                deps=dep_list(kw(val,'dependencies'),m,res,'app' if kind=='app' else 'router')
                nodes[(rel,name)]={'kind':kind,'prefix':pre,'deps':deps,'mod':m,'name':name}
        for n in ast.walk(m.tree):
            if isinstance(n,ast.Call) and call_name(n.func).split('.')[-1]=='include_router' and isinstance(n.func,ast.Attribute):
                parent=call_name(n.func.value); child=n.args[0] if n.args else None
                if isinstance(child,(ast.Name,ast.Attribute)):
                    cname,crel=resolve_include_child(child,m,res)
                    pre=kw(n,'prefix'); pre=pre.value if isinstance(pre,ast.Constant) and isinstance(pre.value,str) else ''
                    includes.append({'parent':parent,'child':cname,'child_rel':crel,'prefix':pre,'deps':dep_list(kw(n,'dependencies'),m,res,'include_router'),'rel':rel,'mod':m})
    def find_node(name,rel,mod,rel_hint=None):
        if rel_hint:
            for (r,n) in nodes:
                if n==name and r==rel_hint: return (r,n)
        for (r,n) in nodes:
            if n==name and r==rel: return (r,n)
        for (r,n) in nodes:
            if n==name: return (r,n)
        return None
    def owner_of(expr,rel,mod):
        if isinstance(expr,ast.Name):
            for (r,n) in nodes:
                if n==expr.id and r==rel: return (r,n)
            for (r,n) in nodes:
                if n==expr.id: return (r,n)
        return None
    # route decorators
    for rel,m in mods.items():
        for fn in ast.walk(m.tree):
            if not isinstance(fn,(ast.FunctionDef,ast.AsyncFunctionDef)): continue
            for dec in fn.decorator_list:
                if not isinstance(dec,ast.Call) or not isinstance(dec.func,ast.Attribute): continue
                method=dec.func.attr
                if method not in ROUTES: continue
                owner=owner_of(dec.func.value,rel,m)
                pv=dec.args[0] if dec.args else kw(dec,'path')
                path=pv.value if isinstance(pv,ast.Constant) and isinstance(pv.value,str) else ''
                mv=kw(dec,'methods')
                methods=[x.value for x in mv.elts if isinstance(x,ast.Constant)] if isinstance(mv,ast.List) else [method.upper()]
                deps=dep_list(kw(dec,'dependencies'),m,res,'route_decorator')
                provs=signature_providers(fn,m,res)+deps
                unresolved=not isinstance(pv,ast.Constant)
                reason='dynamic_route_construction' if unresolved else ''
                routes.append({'owner':owner,'path':path,'methods':[str(x).upper() for x in methods],'endpoint':fn.name,'file':rel,'line':fn.lineno,'is_async':isinstance(fn,ast.AsyncFunctionDef),'providers':provs,'mod':m,'unresolved':unresolved,'reason':reason})
            # add_api_route calls
        for n in ast.walk(m.tree):
            if isinstance(n,ast.Call) and call_name(n.func).split('.')[-1]=='add_api_route' and isinstance(n.func,ast.Attribute):
                owner=owner_of(n.func.value,rel,m)
                pv=n.args[0] if n.args else kw(n,'path')
                path=pv.value if isinstance(pv,ast.Constant) and isinstance(pv.value,str) else ''
                ev=n.args[1] if len(n.args)>1 else kw(n,'endpoint')
                ep=ev.id if isinstance(ev,ast.Name) else ''
                mv=kw(n,'methods'); methods=[x.value for x in mv.elts if isinstance(x,ast.Constant)] if isinstance(mv,ast.List) else ['GET']
                deps=dep_list(kw(n,'dependencies'),m,res,'add_api_route')
                provs=deps
                if ep in m.funcs: provs += signature_providers(m.funcs[ep],m,res)
                routes.append({'owner':owner,'path':path,'methods':[str(x).upper() for x in methods],'endpoint':ep,'file':rel,'line':n.lineno,'is_async':isinstance(m.funcs[ep],ast.AsyncFunctionDef) if ep in m.funcs else False,'providers':provs,'mod':m})
    # propagate router chains
    def chain(app_key):
        # returns list of (node_key, prefix, deps)
        out=[]; q=[(app_key,'',[])]; seen=set()
        while q:
            key,pre,ds=q.pop(0)
            if key in seen: continue
            seen.add(key); node=nodes.get(key)
            if not node: continue
            prefix=pre+node['prefix']
            deps=ds+node['deps']
            out.append((key,prefix,deps))
            for inc in includes:
                if inc['rel']==node['mod'].rel and inc['parent']==node['name']:
                    childkey=find_node(inc['child'],inc['rel'],inc['mod'],inc.get('child_rel'))
                    if childkey: q.append((childkey,prefix+inc['prefix'],deps+inc['deps']))
        return out
    # attach routes to apps
    final=[]
    for r in routes:
        owner=r['owner']
        if not owner: 
            final.append({**r,'app_path':r['path'],'providers':r['providers']}); continue
        appkeys=[k for k,n in nodes.items() if n['kind']=='app']
        placed=False
        for ak in appkeys:
            ch=chain(ak)
            for key,pre,deps in ch:
                if key==owner:
                    provs=list(r['providers'])
                    for p in deps: provs.append(p)
                    final.append({**r,'app_key':ak,'app_path':pre+r['path'],'providers':provs})
                    placed=True
        if not placed:
            final.append({**r,'app_path':r['path'],'providers':r['providers']})
    # APIRoute(path=..., endpoint=..., methods=...) direct construction
    for rel,m in mods.items():
        for n in ast.walk(m.tree):
            if isinstance(n,ast.Call) and call_name(n.func).split('.')[-1]=='APIRoute':
                pv=kw(n,'path'); ev=kw(n,'endpoint'); mv=kw(n,'methods')
                path=pv.value if isinstance(pv,ast.Constant) and isinstance(pv.value,str) else ''
                ep=ev.id if isinstance(ev,ast.Name) else ''
                methods=[x.value for x in mv.elts if isinstance(x,ast.Constant)] if isinstance(mv,ast.List) else ['GET']
                deps=dep_list(kw(n,'dependencies'),m,res,'add_api_route')
                provs=deps
                if ep in m.funcs: provs += signature_providers(m.funcs[ep],m,res)
                final.append({'owner':None,'app_path':path,'path':path,'methods':[str(x).upper() for x in methods],'endpoint':ep,'file':rel,'line':n.lineno,'is_async':isinstance(m.funcs[ep],ast.AsyncFunctionDef) if ep in m.funcs else False,'providers':provs,'mod':m})

    # getattr(app, "get") route construction
    for rel,m in mods.items():
        for n in ast.walk(m.tree):
            if isinstance(n,ast.Call) and call_name(n.func)=='getattr' and len(n.args)>=2 and isinstance(n.args[1],ast.Constant) and n.args[1].value in ROUTES:
                final.append({'owner':None,'app_path':'','path':'','methods':[str(n.args[1].value).upper()],'endpoint':'<getattr>','file':rel,'line':n.lineno,'providers':[],'mod':m,'unresolved':True,'reason':'getattr_or_computed_attribute'})
    # transitive providers
    def transit(p,seen):
        out=[]
        if not p.get('node') or p['qualified'] in seen: return out
        seen.add(p['qualified'])
        n=p['node']; mod=p['mod']
        if p['kind'] in {'function','class'}:
            target=n
            if p['kind']=='class':
                target=next((b for b in n.body if isinstance(b,(ast.FunctionDef,ast.AsyncFunctionDef)) and b.name=='__init__'),None)
            if isinstance(target,(ast.FunctionDef,ast.AsyncFunctionDef)):
                for q in signature_providers(target,mod,res):
                    out.append(q); out.extend(transit(q,seen))
        return out
    def addprov(p,seen,out):
        if not p: return
        qn=p.get('qualified','')
        if qn in seen: return
        seen.add(qn); out.append(p)
        if p.get('node') and p.get('mod'):
            n=p['node']; mod=p['mod']; target=n
            if p.get('kind')=='class' and isinstance(n,ast.ClassDef):
                target=next((b for b in n.body if isinstance(b,(ast.FunctionDef,ast.AsyncFunctionDef)) and b.name=='__init__'),None)
            if isinstance(target,(ast.FunctionDef,ast.AsyncFunctionDef)):
                for q in signature_providers(target,mod,res):
                    q['attached']='transitive'; addprov(q,seen,out)
    for r in final:
        seen=set(); expanded=[]
        for p in r['providers']: addprov(p,seen,expanded)
        r['providers']=expanded
    return final

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--root',required=True); ap.add_argument('--out',required=True); args=ap.parse_args()
    routes=extract(Path(args.root).resolve())
    # serialize
    out=[]
    for r in routes:
        provs=[]
        for p in r['providers']:
            provs.append({'qualified':p.get('qualified',''),'file':p.get('file',''),'line':p.get('line',0),'kind':p.get('kind',''),'is_async':p.get('is_async'),'attached':p.get('attached',''),'unresolved':False,'reason':''})
        out.append({'path':r.get('app_path',r.get('path','')),'methods':r.get('methods',[]),'endpoint':r.get('endpoint',''),'file':r.get('file',''),'line':r.get('line',0),'is_async':bool(r.get('is_async',False)),'providers':provs,'unresolved':bool(r.get('unresolved',False)),'reason':r.get('reason','')})
    Path(args.out).write_text(json.dumps({'routes':out},indent=2)+"\n")
    print(json.dumps({'routes':len(out)}))
if __name__=='__main__': main()
