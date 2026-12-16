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


# --- v2.2 path-prefix joining correction -----------------------------------
# This block changes only route path propagation. Provider discovery and
# resolution above are unchanged.

def _join_router_prefix(prefix, path):
    if not prefix:
        return path
    if not path:
        return prefix
    if path == '/':
        return prefix.rstrip('/') + '/'
    return prefix.rstrip('/') + '/' + path.lstrip('/')


def _eval_const_string(expr, rel, mods, res, fields, seen=None):
    seen = seen or set()
    if expr is None:
        return None
    if isinstance(expr, ast.Constant):
        return expr.value if isinstance(expr.value, str) else None
    if isinstance(expr, ast.Name):
        key = (rel, expr.id)
        if key in seen:
            return None
        seen = seen | {key}
        m = mods.get(rel)
        if m is not None:
            if expr.id in m.assigns:
                return _eval_const_string(m.assigns[expr.id], rel, mods, res, fields, seen)
            if expr.id in m.froms:
                base, orig = m.froms[expr.id]
                tm = res.find_mod(base) or res.find_mod(f'{base}.{orig}') if base else res.find_mod(orig)
                if tm is not None and orig in tm.assigns:
                    return _eval_const_string(tm.assigns[orig], tm.rel, mods, res, fields, seen)
        if expr.id in fields:
            return fields[expr.id]
        return None
    if isinstance(expr, ast.Attribute):
        # settings.API_V1_STR / settings.api_prefix and similar field lookups
        if expr.attr in fields:
            return fields[expr.attr]
        # module_alias.CONSTANT
        if isinstance(expr.value, ast.Name):
            m = mods.get(rel)
            if m is not None:
                tm = None
                if expr.value.id in m.imports:
                    tm = res.find_mod(m.imports[expr.value.id])
                elif expr.value.id in m.froms:
                    base, orig = m.froms[expr.value.id]
                    tm = res.find_mod(f'{base}.{orig}') or res.find_mod(orig) or res.find_mod(base)
                if tm is not None and expr.attr in tm.assigns:
                    return _eval_const_string(tm.assigns[expr.attr], tm.rel, mods, res, fields, seen)
        return None
    if isinstance(expr, ast.Call):
        fn = call_name(expr.func)
        if fn.split('.')[-1] == 'getenv':
            vals = list(expr.args)
            if len(vals) >= 2:
                return _eval_const_string(vals[1], rel, mods, res, fields, seen)
            for k in expr.keywords:
                if k.arg == 'default':
                    return _eval_const_string(k.value, rel, mods, res, fields, seen)
        return None
    if isinstance(expr, ast.BinOp) and isinstance(expr.op, ast.Add):
        a = _eval_const_string(expr.left, rel, mods, res, fields, seen)
        b = _eval_const_string(expr.right, rel, mods, res, fields, seen)
        if a is not None and b is not None:
            return a + b
        return None
    if isinstance(expr, ast.JoinedStr):
        out = []
        for v in expr.values:
            if isinstance(v, ast.Constant) and isinstance(v.value, str):
                out.append(v.value)
            else:
                return None
        return ''.join(out)
    return None


def _collect_field_defaults(mods, res):
    fields = {}
    for rel, m in mods.items():
        for n in ast.walk(m.tree):
            if not isinstance(n, ast.ClassDef):
                continue
            for stmt in n.body:
                if isinstance(stmt, (ast.Assign, ast.AnnAssign)):
                    targets = stmt.targets if isinstance(stmt, ast.Assign) else [stmt.target]
                    val = stmt.value
                    if val is None:
                        continue
                    v = _eval_const_string(val, rel, mods, res, fields, set())
                    if v is not None:
                        for t in targets:
                            if isinstance(t, ast.Name):
                                fields.setdefault(t.id, v)
    return fields


def _module_alias_mod(name, rel, mods, res):
    m = mods.get(rel)
    if m is None:
        return None
    if name in m.froms:
        base, orig = m.froms[name]
        return res.find_mod(f'{base}.{orig}') or res.find_mod(orig) or res.find_mod(base)
    if name in m.imports:
        return res.find_mod(m.imports[name])
    return None


def _find_path_node(name, rel, scope, nodes, mods, res, allow_any_same_file=False):
    for i in range(len(scope), -1, -1):
        key = (rel, scope[:i], name)
        if key in nodes:
            return key
    m = mods.get(rel)
    if m is not None:
        if name in m.froms:
            base, orig = m.froms[name]
            tm = res.find_mod(base) or res.find_mod(f'{base}.{orig}') if base else res.find_mod(orig)
            if tm is not None:
                key = (tm.rel, (), orig)
                if key in nodes:
                    return key
        if name in m.imports:
            tm = res.find_mod(m.imports[name])
            if tm is not None:
                # imported module itself is not a router; only a same-named node
                for k in nodes:
                    if k[0] == tm.rel and k[2] == name:
                        return k
    if allow_any_same_file:
        for k in nodes:
            if k[0] == rel and k[2] == name:
                return k
    return None


def _loop_iterable_values(for_node, rel, mods, res, fields, scope, nodes):
    it = for_node.iter
    if isinstance(it, (ast.List, ast.Tuple)):
        elts = list(it.elts)
        if all(isinstance(e, ast.Constant) and isinstance(e.value, str) for e in elts):
            return 'strings', [e.value for e in elts]
        return 'exprs', elts
    if isinstance(it, ast.Name):
        m = mods.get(rel)
        expr = None
        if m is not None:
            if it.id in m.assigns:
                expr = m.assigns[it.id]
            elif it.id in m.froms:
                base, orig = m.froms[it.id]
                tm = res.find_mod(base) or res.find_mod(f'{base}.{orig}') if base else res.find_mod(orig)
                if tm is not None and orig in tm.assigns:
                    expr = tm.assigns[orig]
        if isinstance(expr, (ast.List, ast.Tuple)):
            elts = list(expr.elts)
            if all(isinstance(e, ast.Constant) and isinstance(e.value, str) for e in elts):
                return 'strings', [e.value for e in elts]
            return 'exprs', elts
    return None


def _eval_import_module_name(expr, var_name, value):
    if isinstance(expr, ast.Constant) and isinstance(expr.value, str):
        return expr.value
    if isinstance(expr, ast.JoinedStr):
        out = []
        for v in expr.values:
            if isinstance(v, ast.Constant) and isinstance(v.value, str):
                out.append(v.value)
            elif isinstance(v, ast.FormattedValue) and isinstance(v.value, ast.Name) and v.value.id == var_name:
                out.append(str(value))
            else:
                return None
        return ''.join(out)
    if isinstance(expr, ast.BinOp) and isinstance(expr.op, ast.Add):
        a = _eval_import_module_name(expr.left, var_name, value)
        b = _eval_import_module_name(expr.right, var_name, value)
        return a + b if a is not None and b is not None else None
    return None


def _resolve_child_expr(child, rel, scope, mods, res, fields, nodes, loops, seen=None):
    seen = seen or set()
    if child is None:
        return []
    # Loop variable or module-import loop child.
    if loops:
        for_node = loops[-1]
        if isinstance(for_node.target, ast.Name):
            var = for_node.target.id
            vals = _loop_iterable_values(for_node, rel, mods, res, fields, scope, nodes)
            if vals is not None:
                kind, items = vals
                if isinstance(child, ast.Name) and child.id == var:
                    out = []
                    if kind == 'strings':
                        # find importlib.import_module assignment in loop body
                        imp_expr = None
                        for n in ast.walk(for_node):
                            if isinstance(n, ast.Assign):
                                for t in n.targets:
                                    if isinstance(t, ast.Name) and t.id == var:
                                        if isinstance(n.value, ast.Call) and call_name(n.value.func).split('.')[-1] == 'import_module':
                                            imp_expr = n.value.args[0] if n.value.args else None
                        if imp_expr is not None:
                            for val in items:
                                modname = _eval_import_module_name(imp_expr, var, val)
                                if not modname:
                                    continue
                                tm = res.find_mod(modname)
                                if tm is not None:
                                    for k in nodes:
                                        if k[0] == tm.rel and k[1] == () and k[2] == 'router':
                                            out.append(k)
                        return out
                    for expr in items:
                        out.extend(_resolve_child_expr(expr, rel, scope, mods, res, fields, nodes, loops[:-1], seen))
                    return out
                if isinstance(child, ast.Attribute) and isinstance(child.value, ast.Name):
                    # loop over module objects imported in the loop body:
                    # either the loop variable itself or a variable assigned
                    # import_module(...) inside the loop body.
                    objvar = child.value.id
                    imp_expr = None
                    for n in ast.walk(for_node):
                        if isinstance(n, ast.Assign):
                            target_names = [t.id for t in n.targets if isinstance(t, ast.Name)]
                        elif isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name) and n.value is not None:
                            target_names = [n.target.id]
                        else:
                            target_names = []
                        if objvar in target_names and isinstance(n.value, ast.Call) and call_name(n.value.func).split('.')[-1] == 'import_module':
                            imp_expr = n.value.args[0] if n.value.args else None
                    if imp_expr is not None and kind == 'strings':
                        out = []
                        for val in items:
                            modname = _eval_import_module_name(imp_expr, var, val)
                            if not modname:
                                continue
                            tm = res.find_mod(modname)
                            if tm is not None:
                                key = (tm.rel, (), child.attr)
                                if key in nodes:
                                    out.append(key)
                        if out:
                            return out
    if isinstance(child, ast.Name):
        key = _find_path_node(child.id, rel, scope, nodes, mods, res, allow_any_same_file=False)
        if key is not None:
            return [key]
        # local/module alias assigned from a router expression or returned by a setup call
        m = mods.get(rel)
        expr = None; target_idx = None
        if m is not None:
            for n in ast.walk(m.tree):
                if isinstance(n, ast.Assign):
                    tnames = [t.id for t in n.targets if isinstance(t, ast.Name)]
                    if child.id in tnames:
                        expr = n.value; target_idx = tnames.index(child.id)
                        break
                elif isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name):
                    if n.target.id == child.id:
                        expr = n.value; target_idx = 0
                        break
        if expr is not None:
            key = (rel, child.id)
            if key not in seen:
                return _resolve_child_expr(expr, rel, scope, mods, res, fields, nodes, [], seen | {key})
        return []
    if isinstance(child, ast.Attribute):
        if isinstance(child.value, ast.Name):
            tm = _module_alias_mod(child.value.id, rel, mods, res)
            if tm is not None:
                key = (tm.rel, (), child.attr)
                if key in nodes:
                    return [key]
                for k in nodes:
                    if k[0] == tm.rel and k[2] == child.attr:
                        return [k]
        return []
    if isinstance(child, ast.Call):
        fn = call_name(child.func)
        # resolve local/imported function and its returned router node(s)
        func_node = None; func_mod = None; func_scope = ()
        if fn:
            last = fn.split('.')[-1]
            m = mods.get(rel)
            if m is not None and last in m.funcs:
                func_node = m.funcs[last]; func_mod = m; func_scope = ()
            elif m is not None and last in m.froms:
                base, orig = m.froms[last]
                tm = res.find_mod(base) or res.find_mod(f'{base}.{orig}') if base else res.find_mod(orig)
                if tm is not None and orig in tm.funcs:
                    func_node = tm.funcs[orig]; func_mod = tm; func_scope = ()
        if func_node is None:
            r = res.resolve_name(fn.split('.')[-1] if fn else '', mods.get(rel))
            if r.get('kind') == 'function' and r.get('node') is not None:
                func_node = r['node']; func_mod = r['mod']; func_scope = ()
        if func_node is not None and func_mod is not None:
            new_scope = ((func_node.name, func_node.lineno),)
            # identify returned router nodes from direct Return statements
            ret_exprs = []
            def collect_returns(node):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node is not func_node:
                    return
                if isinstance(node, ast.Return) and node.value is not None:
                    ret_exprs.append(node.value)
                for c in ast.iter_child_nodes(node):
                    collect_returns(c)
            for stmt in func_node.body:
                collect_returns(stmt)
            out = []
            for ret in ret_exprs:
                exprs = list(ret.elts) if isinstance(ret, ast.Tuple) else [ret]
                # target alias tuple index not available here; return all router nodes in return
                for e in exprs:
                    out.extend(_resolve_child_expr(e, func_mod.rel, new_scope, mods, res, fields, nodes, [], seen))
            # dedup
            uniq = []
            for k in out:
                if k not in uniq:
                    uniq.append(k)
            return uniq
        return []
    return []


def _build_route_paths(mods, res, fields, nodes, route_defs, include_calls):
    # Resolve nodes from assignments in lexical scope.
    def visit(node, rel, scope, loops=()):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            m = mods[rel]
            # route decorators are evaluated in the enclosing scope
            for dec in node.decorator_list:
                if not isinstance(dec, ast.Call) or not isinstance(dec.func, ast.Attribute):
                    continue
                method = dec.func.attr
                if method not in ROUTES:
                    continue
                pv = dec.args[0] if dec.args else kw(dec, 'path')
                path = pv.value if isinstance(pv, ast.Constant) and isinstance(pv.value, str) else ''
                mv = kw(dec, 'methods')
                methods = [x.value for x in mv.elts if isinstance(x, ast.Constant)] if isinstance(mv, ast.List) else [method.upper()]
                route_defs.append({'key': (rel, node.lineno, node.name, tuple(sorted(str(x).upper() for x in methods)), path),
                                   'owner_expr': dec.func.value, 'scope': scope, 'path': path, 'file': rel, 'line': node.lineno,
                                   'endpoint': node.name, 'methods': methods, 'kind': 'decorator'})
            # traverse decorator/default expressions with current scope, then body with new scope
            for dec in node.decorator_list:
                visit(dec, rel, scope, loops)
            for d in list(node.args.defaults) + [x for x in node.args.kw_defaults if x is not None]:
                visit(d, rel, scope, loops)
            new_scope = scope + ((node.name, node.lineno),)
            for stmt in node.body:
                visit(stmt, rel, new_scope, ())
            return
        if isinstance(node, ast.For):
            visit(node.iter, rel, scope, loops)
            visit(node.target, rel, scope, loops)
            for stmt in node.body:
                visit(stmt, rel, scope, loops + (node,))
            for stmt in node.orelse:
                visit(stmt, rel, scope, loops)
            return
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            val = node.value
            if isinstance(val, ast.Call):
                fn_last = call_name(val.func).split('.')[-1]
                if fn_last in {'FastAPI', 'APIRouter'}:
                    pre = _eval_const_string(kw(val, 'prefix'), rel, mods, res, fields, set()) or ''
                    for t in targets:
                        if isinstance(t, ast.Name):
                            nid = (rel, scope, t.id)
                            nodes[nid] = {'rel': rel, 'scope': scope, 'name': t.id,
                                          'kind': 'app' if fn_last == 'FastAPI' else 'router',
                                          'prefix': pre, 'node': node}
            # visit nested expression children for calls, etc.
            for c in ast.iter_child_nodes(node):
                visit(c, rel, scope, loops)
            return
        if isinstance(node, ast.Call):
            fn_last = call_name(node.func).split('.')[-1]
            if fn_last == 'include_router' and isinstance(node.func, ast.Attribute):
                include_calls.append({'node': node, 'file': rel, 'scope': scope, 'loops': loops})
                return
            if fn_last == 'add_api_route' and isinstance(node.func, ast.Attribute):
                pv = node.args[0] if node.args else kw(node, 'path')
                path = pv.value if isinstance(pv, ast.Constant) and isinstance(pv.value, str) else ''
                ev = node.args[1] if len(node.args) > 1 else kw(node, 'endpoint')
                ep = ev.id if isinstance(ev, ast.Name) else ''
                mv = kw(node, 'methods')
                methods = [x.value for x in mv.elts if isinstance(x, ast.Constant)] if isinstance(mv, ast.List) else ['GET']
                route_defs.append({'key': (rel, node.lineno, ep, tuple(sorted(str(x).upper() for x in methods)), path),
                                   'owner_expr': node.func.value, 'scope': scope, 'path': path, 'file': rel, 'line': node.lineno,
                                   'endpoint': ep, 'methods': methods, 'kind': 'add_api_route'})
        for c in ast.iter_child_nodes(node):
            visit(c, rel, scope, loops)

    for rel, m in mods.items():
        visit(m.tree, rel, (), ())

    # Resolve include edges.
    edges = defaultdict(list)
    for inc in include_calls:
        node = inc['node']; rel = inc['file']; scope = inc['scope']; mod = mods[rel]
        parent_expr = node.func.value
        # parent is usually a Name; allow same-file fallback for helper-function app args
        parent_id = None
        if isinstance(parent_expr, ast.Name):
            parent_id = _find_path_node(parent_expr.id, rel, scope, nodes, mods, res, allow_any_same_file=True)
        elif isinstance(parent_expr, ast.Attribute) and isinstance(parent_expr.value, ast.Name):
            tm = _module_alias_mod(parent_expr.value.id, rel, mods, res)
            if tm is not None:
                key = (tm.rel, (), parent_expr.attr)
                if key in nodes:
                    parent_id = key
        if parent_id is None:
            continue
        child_expr = node.args[0] if node.args else None
        children = _resolve_child_expr(child_expr, rel, scope, mods, res, fields, nodes, inc['loops'])
        pre = _eval_const_string(kw(node, 'prefix'), rel, mods, res, fields, set()) or ''
        for cid in children:
            edges[parent_id].append((cid, pre))

    # Enumerate app-to-owner prefix paths.
    app_ids = [k for k, v in nodes.items() if v['kind'] == 'app']
    path_cache = {}
    def paths_for_owner(owner_id):
        if owner_id in path_cache:
            return path_cache[owner_id]
        results = []
        for aid in app_ids:
            stack = [(aid, '', {aid})]
            while stack:
                nid, prefix, seen_nodes = stack.pop()
                p = prefix + nodes[nid]['prefix']
                if nid == owner_id:
                    results.append(p)
                for cid, epre in edges.get(nid, []):
                    if cid in seen_nodes:
                        continue
                    stack.append((cid, p + epre, seen_nodes | {cid}))
        # dedup preserving order
        uniq = []
        for p in results:
            if p not in uniq:
                uniq.append(p)
        path_cache[owner_id] = uniq
        return uniq

    out_defs = []
    for rd in route_defs:
        owner_id = _find_path_node(rd['owner_expr'].id, rd['file'], rd['scope'], nodes, mods, res, allow_any_same_file=False) if isinstance(rd['owner_expr'], ast.Name) else None
        if owner_id is None and isinstance(rd['owner_expr'], ast.Attribute) and isinstance(rd['owner_expr'].value, ast.Name):
            tm = _module_alias_mod(rd['owner_expr'].value.id, rd['file'], mods, res)
            if tm is not None:
                key = (tm.rel, (), rd['owner_expr'].attr)
                if key in nodes:
                    owner_id = key
        paths = []
        if owner_id is not None:
            prefixes = paths_for_owner(owner_id)
            if not prefixes:
                prefixes = [nodes[owner_id]['prefix']]
            for pre in prefixes:
                jp = _join_router_prefix(pre, rd['path'])
                if jp not in paths:
                    paths.append(jp)
        rd2 = dict(rd)
        rd2['owner_id'] = owner_id
        rd2['paths'] = paths
        out_defs.append(rd2)
    return out_defs


def _apply_route_path_join(root, final, mods, res):
    fields = _collect_field_defaults(mods, res)
    nodes = {}
    include_calls = []
    route_defs = _build_route_paths(mods, res, fields, nodes, [], include_calls)
    # Map route-definition keys to corrected path lists (preserve order).
    by_key = defaultdict(list)
    for rd in route_defs:
        by_key[rd['key']].append(rd['paths'])
    used_idx = defaultdict(int)
    result = []
    for r in final:
        key = (r.get('file'), r.get('line'), r.get('endpoint', ''),
               tuple(sorted(str(x).upper() for x in r.get('methods', []))), r.get('path', ''))
        lists = by_key.get(key)
        if not lists:
            result.append(r)
            continue
        # if multiple identical decorator keys, use next path list
        idx = used_idx[key]
        used_idx[key] += 1
        paths = lists[idx] if idx < len(lists) else lists[-1]
        if not paths:
            result.append(r)
            continue
        for pth in paths:
            nr = dict(r)
            nr['app_path'] = pth
            result.append(nr)
    return result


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
    final = _apply_route_path_join(root, final, mods, res)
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
