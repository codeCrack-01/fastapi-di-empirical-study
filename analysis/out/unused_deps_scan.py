import ast,sys,pathlib,collections
root=pathlib.Path(sys.argv[1]);F=(ast.FunctionDef,ast.AsyncFunctionDef);H={"get","post","put","delete","patch","api_route","websocket"}
nm=lambda n:n.id if isinstance(n,ast.Name) else n.attr if isinstance(n,ast.Attribute) else None
isd=lambda n:isinstance(n,ast.Call) and nm(n.func) in("Depends","Security")
def ann(n):
    return isinstance(n,ast.Subscript) and nm(n.value)=="Annotated" and next((x for x in ast.walk(n.slice) if isd(x)),None)
def tgt(d):
    if d is None:return "?"
    a=d.args[0] if d.args else None
    return nm(a) if a is not None and nm(a) else (ast.unparse(a)[:40] if a is not None else "<class>")
tot=collections.Counter()
for repo in sorted(p for p in root.iterdir() if p.is_dir()):
    ts=[];al={}
    for f in repo.rglob("*.py"):
        if any(x in f.parts for x in("node_modules",".venv","venv","site-packages")) or "test" in str(f.relative_to(root)).lower():continue
        try:t=ast.parse(f.read_text(errors="ignore"))
        except Exception:continue
        ts.append((f,t))
        for n in t.body:
            v=getattr(n,"value",None)
            if isinstance(n,(ast.Assign,ast.AnnAssign)) and v is not None and ann(v):
                for q in (n.targets if isinstance(n,ast.Assign) else [n.target]):
                    if nm(q): al[nm(q)]=ann(v)
    c=collections.Counter();un=[];big=[]
    for f,t in ts:
        for fn in ast.walk(t):
            if not isinstance(fn,F) or not any(isinstance(d,ast.Call) and nm(d.func) in H for d in fn.decorator_list):continue
            c["routes"]+=1;a=fn.args;pos=a.posonlyargs+a.args
            df=dict(zip([x.arg for x in pos][len(pos)-len(a.defaults):],a.defaults));df.update({x.arg:y for x,y in zip(a.kwonlyargs,a.kw_defaults) if y})
            deps=[]
            for x in pos+a.kwonlyargs:
                d=df.get(x.arg);d=d if d is not None and isd(d) else (x.annotation is not None and (ann(x.annotation) or al.get(nm(x.annotation)))) or None
                if d:deps.append((x.arg,tgt(d)))
            if deps:c["withdeps"]+=1
            c["deps"]+=len(deps)
            used={n.id for s in fn.body for n in ast.walk(s) if isinstance(n,ast.Name)}
            for p,g in deps:
                if p not in used:
                    auth=any(k in (p+g).lower() for k in("user","auth","admin","role","perm","token","key","require","verify","limit","guard","login","member","access","principal","actor","csrf"))
                    c["unused_auth" if auth else "unused_other"]+=1
                    if not auth:un.append(f"{f.relative_to(repo)}:{fn.lineno} {p}<-{g}")
            if len(deps)>=5:c["ge5"]+=1
    tot.update(c)
    for k in("withdeps","unused_auth","unused_other","ge5"):
        if c[k]:tot["repos_"+k]+=1
    print(repo.name,dict(c));print("   ",*un[:4],sep="\n     ") if un else None
print("TOTAL",dict(tot))
