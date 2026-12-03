"""S1-S4 repository verdict.

The construct extractor counts FastAPI DI spellings (C1-C4). This module maps
additive evidence onto the four-way taxonomy (one row per repository), preferring
strong positive evidence over inferred "ambient" patterns.

Precedence (evidence order): S4 > S2 > S3 > S1. Rationale: S4 (third-party
container, when wired to request path) is the outermost mechanism and outranks
everything; FastAPI DI spellings (Depends/Security/Annotated/generators) are
positive syntactic evidence the framework assembles the graph (S2); S3 is
application-side wiring that happens outside the framework path (ambient-state
providers, local aliases, and the Fowler constructor/setter/attribute/interface
forms); S1 is the residual -- no assembly mechanism and no recognized evidence,
which is NOT the same claim as "no DI exists".

S4 is narrow by design: only known IoC containers count, and we distinguish
import/api/wired grades. Adjacent libraries (fastmcp, fast_depends,
typer_injector) are excluded unless they are true containers. Service locators
are recorded separately and deliberately do NOT make a repository S3: a registry
lookup is a different pattern from dependency injection.
"""

from __future__ import annotations

import pathlib
import sys
from typing import Iterable, Optional

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "extractor"))

from config import is_local_module  # noqa: E402
from manual_di_forms import FOWLER_KINDS, SERVICE_LOCATOR_KINDS  # noqa: E402
from models import FileReport, RepoAggregate  # noqa: E402

EXTERNAL_DI_LIBS = frozenset({
    "aioinject", "antidote", "asgi_container", "asyncdi", "cervantes",
    "decopatch", "dependency_injector", "di", "dishka", "fastapi_injector",
    "flask_injector", "fluid", "inject", "injector", "ioccontainer", "ioclib",
    "kani", "kink", "lagom", "morango", "punq", "pyioc",
    "python_dependency_injector", "servicemanager", "solitary", "svc", "svcs",
    "thiriy", "wired", "wireup",
})

MANUAL_DI_KINDS = (
    "ambient_state_provider", "local_di_alias", "callable_class_dependency",
) + FOWLER_KINDS

# Recorded in the report but never counted toward S3: a registry lookup is a
# service locator, which Fowler distinguishes from the three DI forms.
NON_S3_KINDS = SERVICE_LOCATOR_KINDS

# Two names in the vocabulary collide with unrelated libraries that are common
# on GitHub: `servicemanager` is also PyInstaller's Windows service wrapper, and
# `injector` is a generic word used for hardware/keystroke injectors. Token
# matching cannot separate those, because a collision may legitimately reuse the
# same class names (one firmware repo has its own `Injector` and `InjectError`).
# These therefore require a marker that only real DI usage produces: the
# injection decorator, or the library's distinctive helper functions.
AMBIGUOUS_LIBS = frozenset({"injector", "servicemanager"})

STRICT_DI_TOKENS = frozenset({
    "multiprovider", "singleton", "__deco:inject", "__deco:singleton",
    "get_injector", "ConstructorBinder", "MethodCaller", "AutoBind",
})

# Symbols that only appear when a container is wired into a framework's own
# injection path rather than being declared and left unused.
CONTAINER_WIRING_TOKENS = frozenset({
    "FromDishka", "DishkaRoute", "setup_dishka", "Provide", "ProvideFixture",
    "wire", "wire_module", "modules", "containers", "container",
})
DI_API_TOKENS = {
    "dependency_injector": (
        "containers", "DeclarativeContainer", "providers", "Provider",
        "wire", "inject", "Configuration", "Singleton", "Factory", "Resource",
    ),
    "dishka": ("Dishka", "dishka", "make_async_container", "make_container",
               "FromDishka", "AnyOf", "provide"),
    "injector": ("Injector", "inject", "multiprovider", "singleton", "provide",
                 "InjectorError", "InjectError"),
    "servicemanager": ("ServiceManager", "register", "register_service",
                       "resolve", "get_service", "inject"),
    "ioccontainer": ("ioc", "Container", "Configuration", "Factory", "Singleton"),
    "punq": ("Punq", "Container", "register", "resolve"),
    "kani": ("kani", "Kani", "Component", "inject", "provide"),
    "wired": ("wired", "registry", "inject", "container", "providers"),
    "wireup": ("wireup", "wire", "container", "ServiceContainer", "inject"),
}

# Libraries with no distinctive API surface recorded here still require that the
# module appears in a non-FastAPI Depends import, which is handled separately.
DI_TOKENLESS = frozenset(EXTERNAL_DI_LIBS) - frozenset(DI_API_TOKENS)

# A hand-written class with __call__ passed to Depends(...) is S2, not S3:
# FastAPI resolves the instance exactly as it resolves a provider function, so
# the mechanism is framework DI. docs/construct_catalogue.md already described
# this as a "composition of C1/C2". Only 2 of 2,154 accepted repositories are
# sensitive to this ruling.
CALLABLE_CLASS_IS_S3 = False


PRECEDENCE_ORDER = "evidence"  # evidence-first: S4 > S2 > S3 > S1


class Verdict:
    def __init__(self, label: str, reason: str, evidence: list[str], grade: str | None = None):
        self.label = label
        self.reason = reason
        self.evidence = evidence
        self.grade = grade

    def as_dict(self) -> dict:
        d = {"verdict": self.label, "reason": self.reason, "evidence": self.evidence}
        if self.grade:
            d["grade"] = self.grade
        return d

    def __repr__(self) -> str:
        return f"Verdict({self.label!r}, {self.reason!r})"


def external_di_libs(aggregate, files):
    found: set[str] = set()
    for fr in files:
        if getattr(fr, "is_test", False):
            continue
        hits = set(getattr(fr, "imported_modules", set())) & EXTERNAL_DI_LIBS
        for src in getattr(fr, "non_fastapi_depends_sources", {}).values():
            mod0 = src.split(".")[0] if src else ""
            if mod0 in EXTERNAL_DI_LIBS:
                hits.add(mod0)
        for lib in hits:
            symbols = getattr(fr, "symbols_used", set())
            tokens = DI_API_TOKENS.get(lib)
            if lib in AMBIGUOUS_LIBS:
                if symbols & STRICT_DI_TOKENS:
                    found.add(lib)
            elif tokens is None or (symbols & set(tokens)):
                found.add(lib)
    return sorted(found)


def container_grade(aggregate: RepoAggregate, files: Iterable[FileReport]) -> tuple[str, list[str]]:
    libs = external_di_libs(aggregate, files)
    if not libs:
        return "none", []
    evidence = []
    for fr in files:
        if fr.is_test:
            continue
        for s in getattr(fr, "container_wiring_sites", []):
            evidence.append(s.detail if s.detail else s.kind)
    has_wiring = bool(evidence)
    if has_wiring:
        return "wired", evidence
    return "api", [f"import {lib}" for lib in libs]


def manual_di_kinds(files: Iterable[FileReport]) -> dict[str, list[str]]:
    kinds: dict[str, list[str]] = {}
    for fr in files:
        if fr.is_test:
            continue
        for site in fr.manual_di_sites:
            kinds.setdefault(site.kind, []).append(f"{fr.path}:{site.line} {site.detail}")
        for fn in fr.ambient_state_providers:
            kinds.setdefault("ambient_state_provider", []).append(f"{fr.path} {fn}")
    return kinds


def classify(aggregate: RepoAggregate, files: Iterable[FileReport]) -> Verdict:
    files = list(files)
    libs = external_di_libs(aggregate, files)
    grade, g_evidence = container_grade(aggregate, files)
    if grade == "wired" or grade == "api":
        ev = g_evidence or [f"import {l}" for l in libs]
        libs_list = libs
        return Verdict("S4", f"third-party container imported: {', '.join(libs_list)}", ev, grade=grade)

    has_core_fastapi = (
        aggregate.depends_total
        or aggregate.security_total
        or aggregate.annotated_depends_total
    )
    if has_core_fastapi:
        return Verdict(
            "S2",
            "FastAPI resolves the dependency graph",
            [
                f"depends={aggregate.depends_total}",
                f"security={aggregate.security_total}",
                f"annotated={aggregate.annotated_depends_total}",
                f"yield={aggregate.yield_dep_total}",
            ],
        )

    kinds = manual_di_kinds(files)
    active = [k for k in kinds if k in MANUAL_DI_KINDS]
    if "callable_class_dependency" in kinds and not CALLABLE_CLASS_IS_S3:
        active = [k for k in active if k != "callable_class_dependency"]

    if active:
        counts = ", ".join(f"{k} x{len(kinds[k])}" for k in sorted(active))
        return Verdict(
            "S3",
            f"application-side resolution outside FastAPI DI: {counts}",
            [e for k in sorted(active) for e in kinds[k][:5]],
        )

    return Verdict("S1", "no dependency assembly mechanism detected", [])


def classify_report(report, callables_as_s3: Optional[bool] = None) -> Verdict:
    global CALLABLE_CLASS_IS_S3
    if callables_as_s3 is None:
        return classify(report.aggregate, report.file_details)
    previous = CALLABLE_CLASS_IS_S3
    CALLABLE_CLASS_IS_S3 = callables_as_s3
    try:
        return classify(report.aggregate, report.file_details)
    finally:
        CALLABLE_CLASS_IS_S3 = previous