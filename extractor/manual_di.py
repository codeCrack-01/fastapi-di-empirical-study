"""Manual dependency-injection detection.

The construct extractor answers "which FastAPI DI spellings appear" (Depends,
Security, Annotated, generator/yield). It cannot answer "where does the
dependency come from", which is the question the S1-S4 taxonomy asks. This
module adds the second axis as a *separate* AST pass so the existing construct
counters are never perturbed: it runs its own visitor over the already-parsed
tree and writes only to new fields.

Every kind recorded here is a *candidate*, not a verdict. Hand-rolled DI has no
closed syntactic class, so this detector is precision-first and high-recall is
explicitly not a goal. Kinds are kept separate so precision can be measured per
kind instead of being averaged into one misleading number.
"""

from __future__ import annotations

import ast
import pathlib
from typing import Optional

from config import FASTAPI_DI_NAMES, is_fastapi_module, is_local_module
from models import ManualDiSite

# Names a locally-defined provider helper plausibly uses. Used only to prefer a
# name match when deciding whether an ambient-returning helper looks like a
# provider; a mismatch is not disqualifying on its own.
_PROVIDER_NAME_HINTS = (
    "get_", "resolve_", "require_", "current_", "fetch_", "load_", "build_",
)


class ManualDiVisitor(ast.NodeVisitor):
    """Detects hand-written dependency resolution.

    Nothing here mutates construct-detection state. The visitor keeps its own
    definition/import indexes and reports into its own site list.
    """

    def __init__(self, file_path: pathlib.Path, local_modules: Optional[set[str]] = None):
        self.file_path = file_path
        self.local_modules = local_modules or set()
        self.sites: list[ManualDiSite] = []
        self.ambient_return_functions: list[str] = []
        self._local_defs: dict[str, ast.AST] = {}
        # alias -> (module, original name) for Depends/Security seen in imports
        self._di_aliases: dict[str, tuple[str, str]] = {}
        self._annotated_imported = False
        self._fn_stack: list[str] = []
        self.called_names: set[str] = set()

    # ---------------------------------------------------------------- imports

    def visit_ImportFrom(self, node: ast.ImportFrom):
        module = node.module or ""
        for alias in node.names:
            asname = alias.asname or alias.name
            if alias.name in FASTAPI_DI_NAMES:
                self._di_aliases[asname] = (module, alias.name)
            if module in ("typing", "typing_extensions") and alias.name == "Annotated":
                self._annotated_imported = True
        self.generic_visit(node)

    # ------------------------------------------------------------ definitions

    def visit_ClassDef(self, node: ast.ClassDef):
        self._local_defs[node.name] = node
        self.generic_visit(node)

    def visit_FunctionDef(self, node: ast.FunctionDef):
        self._local_defs[node.name] = node
        self._scan_function(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef):
        self._local_defs[node.name] = node
        self._scan_function(node)

    # ------------------------------------------------------------- main logic

    def _scan_function(self, node: ast.AST) -> None:
        """Analyze one function body, then restore the enclosing context."""
        name = node.name
        self._fn_stack.append(name)
        try:
            body = getattr(node, "body", []) or []
            self._scan_di_positions(node)
            if self._returns_ambient_state(body):
                self.ambient_return_functions.append(name)
        finally:
            self._fn_stack.pop()

    def _scan_di_positions(self, fn_node: ast.AST) -> None:
        """Find hand-written providers plugged into DI machinery."""
        for node in ast.walk(fn_node):
            if not isinstance(node, ast.Call):
                continue
            callee = self._dotted(node.func)
            if callee is None:
                continue
            base, _, attr = callee.rpartition(".")
            di_name = self._di_call_kind(callee)
            if di_name is None:
                continue
            if not node.args:
                continue
            target = self._resolve_dependency_target(node.args[0])
            if target is None:
                continue
            kind, detail = self._classify_dependency(target, di_name)
            if kind is not None:
                self.sites.append(
                    ManualDiSite(
                        line=node.lineno,
                        col=node.col_offset,
                        kind=kind,
                        detail=detail,
                        context_function=self._current_function(),
                    )
                )

    def _di_call_kind(self, callee: str) -> Optional[str]:
        """Return 'Depends'/'Security' if the callee is a DI call, else None."""
        attr = callee.rpartition(".")[2]
        if attr not in FASTAPI_DI_NAMES:
            return None
        if attr in self._di_aliases:
            return attr
        # A bare `Depends(...)` with no matching import is almost always
        # FastAPI's own; only treat it as an alias when we saw the import.
        return None

    def _resolve_dependency_target(self, arg: ast.expr) -> Optional[str]:
        """Map the first argument of a DI call to a name we can classify."""
        if isinstance(arg, ast.Call):
            return self._dotted(arg.func)
        return self._dotted(arg)

    def _classify_dependency(self, target: str, di_name: str) -> tuple[Optional[str], str]:
        """Decide what kind of hand-rolled thing is being injected.

        A locally defined *function* passed to `Depends` is deliberately NOT
        flagged: `Depends(get_db)` over a repo-local provider is the framework's
        own idiom, so it is framework-native DI rather than hand-wired DI. Only
        a hand-written *class* -- which re-implements resolution that FastAPI
        would otherwise do itself -- is recorded here.
        """
        node = self._local_defs.get(target)
        if isinstance(node, ast.ClassDef):
            if self._defines_call(node):
                return (
                    "callable_class_dependency",
                    f"{di_name}({target}) with locally defined __call__",
                )
            return (
                "callable_class_dependency",
                f"{di_name}({target}) with locally defined class",
            )
        if target in self._di_aliases:
            module, original = self._di_aliases[target]
            if self._is_local_module(module):
                return (
                    "local_di_alias",
                    f"{di_name} provided by local module '{module}' as {original}",
                )
        return None, ""

    def _defines_call(self, cls: ast.ClassDef) -> bool:
        return any(
            isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)) and child.name == "__call__"
            for child in cls.body
        )

    def _takes_ambient(self, fn: ast.AST) -> bool:
        args = getattr(fn, "args", None)
        if args is None:
            return False
        for arg in list(args.posonlyargs) + list(args.args) + list(args.kwonlyargs):
            if arg.annotation is not None and self._annotation_mentions_request(arg.annotation):
                return True
        return False

    def _annotation_mentions_request(self, node: ast.AST) -> bool:
        for child in ast.walk(node):
            if isinstance(child, ast.Name) and child.id in ("Request", "WebSocket", "HTTPConnection"):
                return True
        return False

    def record_called_names(self, tree: ast.AST) -> set[str]:
        """Names invoked anywhere in this file, used later as a liveness gate."""
        called: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                name = self._dotted(node.func)
                if name:
                    called.add(name.rpartition(".")[2])
        self.called_names |= called
        return called

    def _is_local_module(self, module: str) -> bool:
        if not module:
            return False
        top = module.split(".")[0]
        if top in self.local_modules:
            return True
        # Relative / intra-package imports such as `from .deps import Security`
        # have no module string; the caller records those as local by passing the
        # owning package name, so an empty or single-segment name is treated as
        # local only when the repo declares it.
        return module in self.local_modules

    # ------------------------------------------------- ambient state plumbing

    def _returns_ambient_state(self, body: list[ast.stmt]) -> bool:
        """True if the function hands back a value pulled off ambient state."""
        for stmt in body:
            if isinstance(stmt, ast.Return) and stmt.value is not None:
                if self._is_ambient_read(stmt.value):
                    return True
        return False

    def _is_ambient_read(self, node: ast.AST) -> bool:
        """Match `app.state.X`, `request.app.state.X`, `request.state.X`.

        A receiver position (`app.state.pool.acquire()`) is deliberately NOT a
        match: resource handles taken off ambient state and used directly are
        lifecycle plumbing, not dependency resolution. Only a value that is
        handed on to a caller counts.
        """
        for child in ast.walk(node):
            if not isinstance(child, ast.Attribute):
                continue
            if child.attr != "state":
                continue
            inner = child.value
            # request.state.X  |  app.state.X  |  websocket.state.X
            # `self` is deliberately absent: `self.state` is a field on the
            # object's own domain model (state machines, dataclasses with a
            # `state` attribute), not ambient framework state. Including it made
            # serializers and reducers look like service locators.
            if isinstance(inner, ast.Name) and inner.id in ("request", "app", "websocket"):
                return True
            if isinstance(inner, ast.Attribute) and isinstance(inner.value, ast.Name):
                # request.app.state.X  |  self.app.state.X
                if inner.attr == "app" and inner.value.id in ("request", "self"):
                    return True
        return False

    # ---------------------------------------------------------------- helpers

    def _current_function(self) -> Optional[str]:
        return self._fn_stack[-1] if self._fn_stack else None

    def _dotted(self, node: ast.AST) -> Optional[str]:
        parts: list[str] = []
        current = node
        while isinstance(current, ast.Attribute):
            parts.append(current.attr)
            current = current.value
        if not isinstance(current, ast.Name):
            return None
        parts.append(current.id)
        return ".".join(reversed(parts))


def scan_manual_di(
    tree: ast.AST,
    file_path: pathlib.Path,
    local_modules: Optional[set[str]] = None,
) -> tuple[list[ManualDiSite], list[str], set[str]]:
    """Run the manual-DI pass.

    Returns (sites, functions returning ambient state, names called in file).
    The third element lets the repo-level pass keep only ambient-state helpers
    that something actually invokes; a helper nobody calls is dead code, not
    a dependency mechanism.
    """
    visitor = ManualDiVisitor(file_path, local_modules)
    visitor.visit(tree)
    visitor.record_called_names(tree)
    return visitor.sites, visitor.ambient_return_functions, visitor.called_names


def looks_like_provider(name: str) -> bool:
    return any(name.startswith(hint) for hint in _PROVIDER_NAME_HINTS)


def scan_imported_modules(tree: ast.AST) -> set[str]:
    """Top-level module names imported anywhere in the file.

    S4 needs this because a third-party container can be used with no
    ``Depends`` import at all (``containers.DeclarativeContainer``), which
    ``non_fastapi_depends_sources`` cannot see. Only the leading dotted
    component is kept, since that is the unit the S4 vocabulary is written in.
    """
    modules: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                modules.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                continue
            if node.module:
                modules.add(node.module.split(".")[0])
    return modules


def scan_symbols_used(tree: ast.AST) -> set[str]:
    """Every identifier the file reads, plus decorator markers.

    Paired with :func:`scan_imported_modules` this lets a detector separate
    "imported a name" from "used that library's API". Needed because some
    library names collide with unrelated packages that ship under the same
    word, so the import alone cannot establish what a dependency mechanism is.

    Decorators are recorded as ``__deco:<name>`` because position matters:
    ``inject`` used as ``@inject`` is injection, whereas a local variable also
    called ``injector`` is just a name. Without the marker the two are
    indistinguishable, which is exactly how a keystroke-injection helper for
    embedded firmware gets mistaken for the ``injector`` DI library.
    """
    symbols: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            symbols.add(node.id)
        elif isinstance(node, ast.Attribute):
            symbols.add(node.attr)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            for deco in node.decorator_list:
                target = deco.func if isinstance(deco, ast.Call) else deco
                if isinstance(target, ast.Name):
                    symbols.add(f"__deco:{target.id}")
                elif isinstance(target, ast.Attribute):
                    symbols.add(f"__deco:{target.attr}")
    return symbols