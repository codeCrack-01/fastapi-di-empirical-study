# Task 2 baseline rule text

Extractor source: `extractor/visitor.py` at git commit `e4acdbf`.
Report extractor versions: v0.4 reports `0.2.1`; v0.5 reports `0.5.0` (the
version used for the baseline site tables here).

## Primary rule: default-parameter Depends only

The primary baseline rule is the extractor's signature-default path. The
relevant source, quoted verbatim:

```python
def _extract_signature_depends(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> list[DependsCall]:
    results: list[DependsCall] = []
    all_positional = node.args.posonlyargs + node.args.args
    defaults = node.args.defaults
    offset = len(all_positional) - len(defaults)
    for i, arg in enumerate(all_positional):
        self._check_annotation_for_annotated_depends(arg)
        idx = i - offset
        if 0 <= idx < len(defaults):
            dep = self._process_default_as_depends(arg, defaults[idx])
            if dep:
                dep.in_signature = True
                results.append(dep)
    for i, arg in enumerate(node.args.kwonlyargs):
        self._check_annotation_for_annotated_depends(arg)
        if i < len(node.args.kw_defaults):
            dep = self._process_default_as_depends(arg, node.args.kw_defaults[i])
            if dep:
                dep.in_signature = True
                results.append(dep)
    return results
```

```python
def _process_default_as_depends(self, arg: ast.arg, default_node: ast.expr) -> Optional[DependsCall]:
    if not isinstance(default_node, ast.Call):
        return None
    call = default_node
    if not self._is_fastapi_di_call(call):
        return None
    self._processed_call_locations.add((call.lineno, call.col_offset))
    call_name = self._get_di_call_name(call)
    if call_name == "Security":
        ...
        return None
    if call_name == "Depends":
        arg_name = self._extract_depends_arg(call)
        dep_call = DependsCall(
            line=call.lineno,
            col=call.col_offset,
            argument=arg_name,
            context_function=self._current_function,
            context_class=self._current_class,
            is_cached=arg_name in self._cached_functions,
            is_async_target=self._function_async.get(arg_name),
        )
        return dep_call
    return None
```

```python
def _is_fastapi_di_call(self, node: ast.Call) -> bool:
    name = self._resolve_callable(node.func)
    if name is None:
        return False
    resolved = self._resolve_import_name(name)
    if resolved is None:
        return False
    return name.split(".")[-1] in FASTAPI_DI_NAMES

def _get_di_call_name(self, node: ast.Call) -> Optional[str]:
    name = self._resolve_callable(node.func)
    if name is None:
        return None
    resolved = self._resolve_import_name(name)
    if resolved is None:
        return None
    return name.split(".")[-1]
```

```python
FASTAPI_DI_NAMES = {"Depends", "Security"}
```

Import binding is recorded in `visit_ImportFrom`:

```python
if is_fastapi_module(module) and alias.name in FASTAPI_DI_NAMES:
    self._di_name_map[asname] = f"{module}.{alias.name}"
```

So the primary baseline rule resolves `Depends` only when it is imported
from `fastapi` (or a `fastapi.*` module) as a bare name or import alias. It does
not resolve `fastapi.Depends(...)` through a module object, and it does not
resolve a local function named `Depends`.

## Secondary rule: full baseline including Annotated

The full baseline rule adds signature `Annotated[..., Depends(...)]`:

```python
def _check_annotation_for_annotated_depends(self, arg: ast.arg):
    if arg.annotation and isinstance(arg.annotation, ast.Subscript):
        sub = arg.annotation
        anno_dep = self._check_annotated_subscript(sub)
        if anno_dep:
            self.report.annotated_depends.append(anno_dep)
```

It also records `Security(...)` separately and router/app `dependencies=[...]`
entries. The full baseline site table below uses the persisted v0.5 report
fields `depends_calls` (`in_signature=True`), `annotated_depends`,
`security_calls`, `router_dep_calls`, and `app_dep_calls`.

## Difference from zift

- Zift matches any `Depends(...)` call used as a parameter default, regardless
  of import, including a local function named `Depends`.
- The baseline primary matches only `Depends` bound to a `fastapi` import, but
  it does resolve import aliases.
- Neither primary rule matches `fastapi.Depends(...)` through a module object.
