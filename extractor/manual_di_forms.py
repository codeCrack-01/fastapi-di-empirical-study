"""Fowler dependency-injection form detection.

``manual_di.py`` answers a coarse question: is there hand-written resolution
outside FastAPI's own ``Depends``? This pass narrows that question to the forms
Fowler distinguishes -- **constructor**, **setter**, and **interface**
injection -- plus explicit **attribute** injection, and keeps **service locator**
(a registry lookup) separate from all four, because it is a different pattern
with different coupling and must not be folded into the same bucket.

Design: precision-first. A form fires only when BOTH halves of a
dependency-supply relationship are visible in the AST:

  * the *consumer* half -- a class or method that RECEIVES a collaborator and
    stores it for later use; and
  * the *supplier* half -- a call site that HANDS a constructed object in.

A class whose ``__init__`` merely takes arguments is not injection; an attribute
assignment is not injection unless something is being supplied into it. Holding
both halves is what keeps ordinary data classes, DTOs and one-off construction
out of S3, and is exactly the "bounded AST evidence of a dependency-supply
relationship" the classifier demands before it will call an attribute assignment
injection.

This pass never mutates construct-detection state. It runs over the already
parsed tree and reports into the same ``ManualDiSite`` list the manual pass
uses, adding two provenance fields (``evidence_type``, ``confidence``) so each
form's precision can be measured on its own.

Limitations, stated rather than hidden:

  * Only same-repository classes are linked. A consumer defined here and
    constructed in the same repository is a constructor-injection hit whether the
    two live in one file or two; a class whose supplier lives outside the
    repository cannot be seen and is not counted.
  * Interface injection is the hardest of the three to observe statically. It is
    reported only when a concrete implementer AND an invocation that supplies a
    constructed object are both present, and is always marked ``heuristic``.
  * Service locator is recorded but deliberately excluded from S3 (see
    ``verdict.py``); it is not one of Fowler's three forms.
"""

from __future__ import annotations

import ast
import pathlib
from dataclasses import dataclass, field
from typing import Optional

from config import is_local_module
from models import ManualDiSite

CONSTRUCTOR = "constructor_injection"
SETTER = "setter_injection"
ATTRIBUTE = "attribute_injection"
INTERFACE = "interface_injection"
SERVICE_LOCATOR = "service_locator"

# The three Fowler forms this pass can classify into S3, plus explicit attribute
# injection. Kept as a tuple so ordering is stable in reports and tests.
FOWLER_KINDS = (CONSTRUCTOR, SETTER, ATTRIBUTE, INTERFACE)

# Recorded but NOT part of S3: a service locator is a registry lookup, which is
# a different mechanism from dependency injection, not a fourth spelling of it.
SERVICE_LOCATOR_KINDS = (SERVICE_LOCATOR,)

# Calls that build ordinary values, never collaborators. A call to one of these
# is never treated as "a dependency was supplied", so `C(int(x))` or
# `C(dict(a=1))` cannot make a class look injected.
_VALUE_CALLS = {
    "dict", "list", "set", "tuple", "frozenset", "str", "int", "float", "bool",
    "bytes", "bytearray", "complex", "len", "sorted", "range", "open", "print",
    "super", "type", "object", "isinstance", "getattr", "setattr", "hasattr",
    "delattr", "enumerate", "zip", "map", "filter", "min", "max", "sum", "any",
    "all", "abs", "round", "repr", "id", "iter", "next", "vars", "dir",
    "callable", "format", "property", "classmethod", "staticmethod", "partial",
    "reversed", "slice", "divmod", "pow", "hash", "ord", "chr", "bin", "hex",
    "Exception", "ValueError", "KeyError", "RuntimeError", "TypeError",
    "StopIteration", "NotImplementedError", "TimeoutError", "OSError", "IOError",
    "AttributeError", "IndexError", "ZeroDivisionError", "HTTPException",
}

# Annotations that describe plain data rather than a collaborator. A stored
# parameter annotated as one of these is not on its own evidence of a
# dependency, so it cannot by itself qualify a class as an injection consumer.
_NON_DEP_ANNOTATIONS = {
    "int", "str", "float", "bool", "bytes", "bytearray", "complex", "object",
    "list", "dict", "set", "tuple", "frozenset", "None", "Any", "Optional",
    "Union", "List", "Dict", "Set", "Tuple", "Sequence", "Mapping",
    "MutableMapping", "Iterable", "Iterator", "Awaitable", "Callable", "Type",
    "Literal", "Annotated", "Final", "ClassVar", "datetime", "date", "time",
    "timedelta", "Decimal", "UUID", "Path", "Enum", "Text", "PurePath",
}

# Setter-name shapes. A method that stores a collaborator under one of these
# names on an existing object is the setter half of Fowler's setter injection.
_SETTER_PREFIXES = ("set_", "inject_", "configure_", "with_", "attach_", "bind_")
_SETTER_EXACT = {"set", "inject", "configure", "attach", "bind", "wire"}

# Bases / metaclasses that declare an interface (Fowler interface injection).
_INTERFACE_BASES = {"ABC", "Protocol", "ABCMeta"}
_ABSTRACT_DECOS = {"abstractmethod", "__deco:abstractmethod", "abstractproperty"}

# Names that conventionally hold a registry/container in a hand-rolled service
# locator. Used only to separate the pattern from the three DI forms.
_REGISTRY_NAMES = {
    "container", "registry", "locator", "service_locator", "services",
    "provider_registry", "registry_service", "service_registry", "objects",
}
_REGISTRY_METHODS = {"get", "resolve", "lookup", "provide", "get_service", "find"}


@dataclass
class Consumer:
    """A class that RECEIVES collaborators and stores them (the consumer half)."""

    name: str
    path: str
    line: int
    col: int
    attrs: list[str]  # attributes that hold a stored collaborator
    used: list[str]  # attributes later invoked as collaborators
    classy: list[str]  # stored parameters annotated as a non-data type

    def qualifies(self) -> bool:
        return bool(self.attrs) and bool(self.used or self.classy)


@dataclass
class Construction:
    """A call that CONSTRUCTS a class, with the supplier half recorded."""

    callee: str
    path: str
    line: int
    col: int
    supplied: list[str]  # the arguments that carried a constructed object
    context: Optional[str] = None


@dataclass
class SetterDef:
    """A setter method that stores a collaborator (the consumer half)."""

    method: str
    owner: str
    attrs: list[str]
    path: str
    line: int
    col: int


@dataclass
class SetterInvocation:
    """A call that hands a constructed object to a setter (the supplier half)."""

    method: str
    path: str
    line: int
    col: int
    detail: str
    context: Optional[str] = None


@dataclass
class FormFacts:
    """Everything one file contributes to the cross-file constructor link."""

    path: str = ""
    consumers: list[Consumer] = field(default_factory=list)
    constructions: list[Construction] = field(default_factory=list)
    setter_defs: list[SetterDef] = field(default_factory=list)
    setter_calls: list[SetterInvocation] = field(default_factory=list)
    sites: list[ManualDiSite] = field(default_factory=list)


def _dotted(node: ast.AST) -> Optional[str]:
    parts: list[str] = []
    current = node
    while isinstance(current, ast.Attribute):
        parts.append(current.attr)
        current = current.value
    if isinstance(current, ast.Name):
        parts.append(current.id)
        return ".".join(reversed(parts))
    return None


def _last(name: str) -> str:
    return name.rpartition(".")[2]


def _expr_label(node: ast.AST) -> str:
    """Short human label for an expression, for the evidence detail string."""
    if isinstance(node, ast.Call):
        return _dotted(node.func) or "<expr>"
    if isinstance(node, ast.Name):
        return node.id
    dotted = _dotted(node)
    return dotted or "<expr>"


def _annotation_base_names(node: ast.AST) -> set[str]:
    """Leaf names inside an annotation, unwrapping Optional[...]/list[...] etc."""
    names: set[str] = set()
    for child in ast.walk(node):
        if isinstance(child, ast.Name):
            names.add(child.id)
        elif isinstance(child, ast.Constant) and isinstance(child.value, str):
            names.add(child.value)
    return names


def _is_classy_annotation(node: ast.AST) -> bool:
    """True if the annotation names a type that could be a collaborator."""
    names = _annotation_base_names(node)
    if not names:
        return False
    return bool(names - _NON_DEP_ANNOTATIONS)


class _FileScanner:
    def __init__(self, tree: ast.AST, file_path: pathlib.Path,
                 local_modules: Optional[set[str]] = None):
        self.tree = tree
        self.path = file_path
        self.local_modules = local_modules or set()
        self.aliases: dict[str, str] = {}  # asname -> original symbol
        self.class_defs: dict[str, ast.ClassDef] = {}
        self.constructed: set[str] = set()  # locals bound from a constructed call
        self.constructed_classes: dict[str, str] = {}  # local -> in-file class
        self.facts = FormFacts()
        self._parents: dict[int, ast.AST] = {}

    # ------------------------------------------------------------- discovery

    def prepare(self) -> None:
        for node in ast.walk(self.tree):
            for child in ast.iter_child_nodes(node):
                self._parents[id(child)] = node
        for node in ast.walk(self.tree):
            if isinstance(node, ast.ImportFrom):
                module = node.module or ""
                if module and not is_local_module(module, self.local_modules):
                    continue
                for alias in node.names:
                    if alias.asname:
                        self.aliases[alias.asname] = alias.name
            elif isinstance(node, (ast.Import,)):
                continue
        for node in ast.walk(self.tree):
            if isinstance(node, ast.ClassDef):
                self.class_defs[node.name] = node
        # Second pass: `constructed` needs the full class table to know which
        # locals are instances of a class DEFINED IN THIS FILE (used by the
        # strict attribute-injection rule below).
        for node in ast.walk(self.tree):
            if isinstance(node, ast.Assign):
                value = node.value
                if isinstance(value, ast.Call) and self._is_dep_call(value):
                    for target in node.targets:
                        if isinstance(target, ast.Name):
                            self.constructed.add(target.id)
                            local = self._local_class_of(value)
                            if local is not None:
                                self.constructed_classes[target.id] = local
            elif isinstance(node, ast.AnnAssign) and isinstance(node.value, ast.Call):
                if self._is_dep_call(node.value) and isinstance(node.target, ast.Name):
                    self.constructed.add(node.target.id)
                    local = self._local_class_of(node.value)
                    if local is not None:
                        self.constructed_classes[node.target.id] = local

    def _resolve(self, name: str) -> str:
        return self.aliases.get(name, name)

    def _is_value_call(self, call: ast.Call) -> bool:
        callee = _dotted(call.func)
        if callee is None:
            return False
        return _last(callee) in _VALUE_CALLS

    def _is_dep_call(self, call: ast.Call) -> bool:
        """True if this call constructs a collaborator rather than a value.

        Only class-like construction counts: a CapWords callee, or a callee that
        is a class defined in this file. This is the line that keeps an ordinary
        method call (`self._raw.cursor()`), a factory function (`parse_log()`),
        or any lower-case helper out of the supplier role -- treating those as
        "a dependency was supplied" is what turns result/DTO objects such as
        `CompilationResult(...)` into false positives.
        """
        callee = _dotted(call.func)
        if callee is None or self._is_value_call(call):
            return False
        last = _last(callee)
        return last[:1].isupper() or last in self.class_defs

    def _local_class_of(self, call: ast.Call) -> Optional[str]:
        """The in-file class this call constructs, or None."""
        callee = _dotted(call.func)
        if callee is None:
            return None
        name = _last(callee)
        return name if name in self.class_defs else None

    def _is_constructed_dep(self, node: ast.AST) -> bool:
        """True if this expression hands a constructed object in."""
        if isinstance(node, ast.Call):
            return self._is_dep_call(node)
        if isinstance(node, ast.Name):
            return node.id in self.constructed
        return False

    # ------------------------------------------------------- consumer side

    def scan_classes(self) -> None:
        for cls in self.class_defs.values():
            init = self._find_method(cls, "__init__")
            if init is None:
                continue
            params = self._params(init)
            stored, classy = self._stored_attrs(init, params)
            if not stored:
                continue
            used = self._invoked_attrs(cls, stored)
            self.facts.consumers.append(Consumer(
                name=cls.name, path=str(self.path), line=cls.lineno,
                col=cls.col_offset, attrs=sorted(stored), used=sorted(used),
                classy=sorted(classy),
            ))

    def _find_method(self, cls: ast.ClassDef, name: str) -> Optional[ast.AST]:
        for child in cls.body:
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)) and child.name == name:
                return child
        return None

    def _params(self, fn: ast.AST) -> dict[str, Optional[ast.AST]]:
        args = getattr(fn, "args", None)
        if args is None:
            return {}
        out: dict[str, Optional[ast.AST]] = {}
        for arg in list(args.posonlyargs) + list(args.args) + list(args.kwonlyargs):
            if arg.arg in ("self", "cls"):
                continue
            out[arg.arg] = arg.annotation
        return out

    def _stored_attrs(self, init: ast.AST, params: dict[str, Optional[ast.AST]]
                      ) -> tuple[list[str], list[str]]:
        stored: list[str] = []
        classy: list[str] = []
        for node in ast.walk(init):
            if not isinstance(node, (ast.Assign, ast.AnnAssign)):
                continue
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            value = node.value
            if not isinstance(value, ast.Name) or value.id not in params:
                continue
            for target in targets:
                if (isinstance(target, ast.Attribute)
                        and isinstance(target.value, ast.Name)
                        and target.value.id == "self"):
                    stored.append(target.attr)
                    if params.get(value.id) is not None and _is_classy_annotation(params[value.id]):
                        classy.append(target.attr)
        return stored, classy

    def _invoked_attrs(self, cls: ast.ClassDef, attrs: list[str]) -> set[str]:
        """Attributes read AND used as the base of a call, i.e. collaborators."""
        invoked: set[str] = set()
        want = set(attrs)
        for node in ast.walk(cls):
            if not isinstance(node, ast.Call):
                continue
            base = self._self_attr_base(node.func)
            if base in want:
                invoked.add(base)
        return invoked

    def _self_attr_base(self, node: ast.AST) -> Optional[str]:
        current = node
        while isinstance(current, ast.Attribute):
            if (isinstance(current.value, ast.Attribute)
                    and isinstance(current.value.value, ast.Name)
                    and current.value.value.id == "self"
                    and current.value.attr):
                return current.value.attr
            current = current.value
        return None

    # ------------------------------------------------------- supplier side

    def scan_constructions(self) -> None:
        for node in ast.walk(self.tree):
            if not isinstance(node, ast.Call):
                continue
            callee = _dotted(node.func)
            if callee is None or self._is_value_call(node):
                continue
            supplied = []
            for arg in list(node.args):
                if self._is_constructed_dep(arg):
                    supplied.append(_expr_label(arg))
            for kw in node.keywords:
                if kw.value is not None and self._is_constructed_dep(kw.value):
                    supplied.append(f"{kw.arg}={_expr_label(kw.value)}")
            if supplied:
                self.facts.constructions.append(Construction(
                    callee=self._resolve(_last(callee)), path=str(self.path),
                    line=node.lineno, col=node.col_offset, supplied=supplied,
                    context=self._enclosing_fn(node),
                ))

    # ------------------------------------------------ setter / attribute / sl

    def scan_setters(self) -> None:
        for inv in self._setter_invocations():
            self.facts.setter_calls.append(inv)
        for cls in self.class_defs.values():
            for child in cls.body:
                if not isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    continue
                if not self._is_setter_name(child.name):
                    continue
                params = self._params(child)
                stored, _ = self._stored_attrs(child, params)
                if not stored:
                    continue
                self.facts.setter_defs.append(SetterDef(
                    method=child.name, owner=cls.name, attrs=sorted(stored),
                    path=str(self.path), line=child.lineno, col=child.col_offset,
                ))

    def _is_setter_name(self, name: str) -> bool:
        return name in _SETTER_EXACT or name.startswith(_SETTER_PREFIXES)

    def _setter_invocations(self) -> list[SetterInvocation]:
        out: list[SetterInvocation] = []
        for node in ast.walk(self.tree):
            if not isinstance(node, ast.Call):
                continue
            callee = _dotted(node.func)
            if callee is None or "." not in callee:
                continue
            detail = self._supplied_call_detail(node)
            if detail is not None:
                out.append(SetterInvocation(
                    method=_last(callee), path=str(self.path), line=node.lineno,
                    col=node.col_offset, detail=detail,
                    context=self._enclosing_fn(node),
                ))
        return out

    def _supplied_call_detail(self, call: ast.Call) -> Optional[str]:
        supplied = []
        for arg in list(call.args):
            if self._is_constructed_dep(arg):
                supplied.append(_expr_label(arg))
        for kw in call.keywords:
            if kw.value is not None and self._is_constructed_dep(kw.value):
                supplied.append(f"{kw.arg}={_expr_label(kw.value)}")
        if not supplied:
            return None
        return ", ".join(supplied)

    def scan_attributes(self) -> None:
        """Explicit attribute injection: `obj.dep = <collaborator>`.

        This is the weakest of the four forms and the easiest to over-report, so
        it fires only under a conjunction of bounded AST facts, not on an
        attribute write alone:

          1. the RHS constructs a class DEFINED IN THIS FILE (a collaborator, not
             a library value type such as ``openpyxl.styles.Alignment``);
          2. the receiver is a local bound to an instance of an in-file class
             (so ``cell.value = ...`` on a library object cannot qualify);
          3. the assigned attribute is *later invoked as a collaborator on that
             same receiver* -- ``obj.dep.method(...)`` -- which is the evidence
             that something is being supplied for the receiver to use, rather
             than an ordinary attribute write.

        Excluded by construction: `self.<x> = <param>` (constructor/setter
        storage), library-object attribute writes, and any assignment whose
        attribute is never used as a collaborator.
        """
        for node in ast.walk(self.tree):
            if not isinstance(node, (ast.Assign, ast.AnnAssign)):
                continue
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            value = node.value
            if not isinstance(value, ast.Call) or self._is_value_call(value):
                continue
            if self._local_class_of(value) is None:
                continue
            for target in targets:
                if not isinstance(target, ast.Attribute):
                    continue
                owner = target.value
                if not (isinstance(owner, ast.Name) and owner.id not in ("self", "cls")
                        and owner.id in self.constructed_classes):
                    continue
                if not self._attr_invoked_as_collaborator(node, owner.id, target.attr):
                    continue
                self.facts.sites.append(ManualDiSite(
                    line=node.lineno, col=node.col_offset, kind=ATTRIBUTE,
                    detail=(f"{owner.id}.{target.attr} = {_expr_label(value)} "
                            f"(later invoked on {owner.id})"),
                    context_function=self._enclosing_fn(node), evidence_type="attribute",
                    confidence="heuristic",
                ))

    def _attr_invoked_as_collaborator(self, assign: ast.AST, owner: str,
                                      attr: str) -> bool:
        """True if `owner.attr` is used as the base of a call in the same scope."""
        scope: ast.AST = self.tree
        current = self._parents.get(id(assign))
        while current is not None:
            if isinstance(current, (ast.FunctionDef, ast.AsyncFunctionDef)):
                scope = current
                break
            current = self._parents.get(id(current))
        for node in ast.walk(scope):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Attribute):
                inner = func.value
                if (isinstance(inner.value, ast.Name) and inner.value.id == owner
                        and inner.attr == attr):
                    return True
            elif isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
                if func.value.id == owner and func.attr == attr:
                    return True
        return False

    def scan_service_locators(self) -> None:
        for node in ast.walk(self.tree):
            if isinstance(node, ast.Call):
                callee = _dotted(node.func)
                if callee and "." in callee:
                    base, _, method = callee.rpartition(".")
                    if _last(base).lower() in _REGISTRY_NAMES and method in _REGISTRY_METHODS:
                        self.facts.sites.append(ManualDiSite(
                            line=node.lineno, col=node.col_offset, kind=SERVICE_LOCATOR,
                            detail=f"registry lookup {callee}(...)",
                            context_function=self._enclosing_fn(node),
                            evidence_type="service_locator", confidence="heuristic",
                        ))
            elif isinstance(node, ast.Subscript):
                base = _dotted(node.value)
                if base and _last(base).lower() in _REGISTRY_NAMES:
                    self.facts.sites.append(ManualDiSite(
                        line=node.lineno, col=node.col_offset, kind=SERVICE_LOCATOR,
                        detail=f"registry subscript {base}[...]",
                        context_function=self._enclosing_fn(node),
                        evidence_type="service_locator", confidence="heuristic",
                    ))

    # ------------------------------------------------------ interface injection

    def scan_interfaces(self) -> None:
        interfaces: dict[str, str] = {}  # interface class -> injection method
        for cls in self.class_defs.values():
            if not self._is_interface(cls):
                continue
            method = self._injection_method(cls)
            if method is not None:
                interfaces[cls.name] = method
        if not interfaces:
            return
        implementations: dict[str, list[str]] = {}
        for cls in self.class_defs.values():
            for base in cls.bases:
                base_name = _last(_dotted(base) or "")
                if base_name in interfaces:
                    implementations.setdefault(base_name, []).append(cls.name)
        invocations: dict[str, list[SetterInvocation]] = {}
        for inv in self._setter_invocations():
            invocations.setdefault(inv.method, []).append(inv)
        for iface, method in interfaces.items():
            for impl in implementations.get(iface, []):
                for inv in invocations.get(method, []):
                    self.facts.sites.append(ManualDiSite(
                        line=inv.line, col=inv.col, kind=INTERFACE,
                        detail=f"{impl} (implements {iface}) receives {inv.detail} "
                               f"via {method}(...)",
                        context_function=inv.context, evidence_type="interface",
                        confidence="heuristic",
                    ))

    def _is_interface(self, cls: ast.ClassDef) -> bool:
        for base in cls.bases:
            if _last(_dotted(base) or "") in _INTERFACE_BASES:
                return True
        for kw in cls.keywords:
            if kw.arg == "metaclass" and _last(_dotted(kw.value) or "") == "ABCMeta":
                return True
        return False

    def _injection_method(self, cls: ast.ClassDef) -> Optional[str]:
        for child in cls.body:
            if not isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            if not self._params(child):
                continue
            decos = {
                f"__deco:{_last(_dotted(d.func if isinstance(d, ast.Call) else d) or '')}"
                for d in child.decorator_list
            }
            if decos & _ABSTRACT_DECOS:
                return child.name
        return None

    # ---------------------------------------------------------------- helpers

    def _enclosing_fn(self, node: ast.AST) -> Optional[str]:
        current = self._parents.get(id(node))
        while current is not None:
            if isinstance(current, (ast.FunctionDef, ast.AsyncFunctionDef)):
                return current.name
            current = self._parents.get(id(current))
        return None


def scan_fowler_forms(tree: ast.AST, file_path: pathlib.Path,
                      local_modules: Optional[set[str]] = None) -> FormFacts:
    """Detect the Fowler DI forms in one file, returning facts + direct sites."""
    scanner = _FileScanner(tree, file_path, local_modules)
    scanner.prepare()
    scanner.scan_classes()
    scanner.scan_constructions()
    scanner.scan_setters()
    scanner.scan_attributes()
    scanner.scan_service_locators()
    scanner.scan_interfaces()
    scanner.facts.path = str(file_path)
    scanner.facts.sites.sort(key=lambda s: (s.line, s.col, s.kind))
    return scanner.facts


def link_constructor_injection(
    facts_list: list[FormFacts],
) -> list[tuple[str, ManualDiSite]]:
    """Link consumers to suppliers across files and emit constructor sites.

    Performed at repository scope, not per file, because the consumer class and
    the composition root that supplies it routinely live in different modules.
    Each site is returned with the path of the file that contains the supplier,
    so it can be attached to the right FileReport.
    """
    consumers: dict[str, list[Consumer]] = {}
    for facts in facts_list:
        for consumer in facts.consumers:
            if consumer.qualifies():
                consumers.setdefault(consumer.name, []).append(consumer)

    out: list[tuple[str, ManualDiSite]] = []
    for facts in facts_list:
        for con in facts.constructions:
            for consumer in consumers.get(con.callee, []):
                out.append((facts.path, ManualDiSite(
                    line=con.line, col=con.col, kind=CONSTRUCTOR,
                    detail=(f"{con.callee}(...) receives {', '.join(con.supplied)} "
                            f"stored as {', '.join(consumer.attrs)}"),
                    context_function=con.context, evidence_type="constructor",
                    confidence="direct",
                )))
    out.sort(key=lambda item: (item[0], item[1].line, item[1].col))
    return out


def link_setter_injection(
    facts_list: list[FormFacts],
) -> list[tuple[str, ManualDiSite]]:
    """Link setter definitions to supplier calls across files.

    A setter is defined on the class but usually invoked from a composition root
    in another module, so the two halves are joined at repository scope.
    """
    defs: dict[str, list[SetterDef]] = {}
    for facts in facts_list:
        for d in facts.setter_defs:
            defs.setdefault(d.method, []).append(d)

    out: list[tuple[str, ManualDiSite]] = []
    for facts in facts_list:
        for inv in facts.setter_calls:
            for d in defs.get(inv.method, []):
                out.append((inv.path, ManualDiSite(
                    line=inv.line, col=inv.col, kind=SETTER,
                    detail=(f"{d.owner}.{inv.method}(...) sets "
                            f"{', '.join(d.attrs)} from {inv.detail}"),
                    context_function=inv.context, evidence_type="setter",
                    confidence="direct",
                )))
    out.sort(key=lambda item: (item[0], item[1].line, item[1].col))
    return out
