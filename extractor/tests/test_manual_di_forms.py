"""Regression tests for the Fowler DI-form detector (extractor/manual_di_forms.py).

The S3 detector began life as three kinds (ambient-state provider, local
Depends/Security alias, callable class). This suite pins the expansion to the
canonical forms -- constructor, setter, attribute and interface injection -- and,
just as importantly, pins the NEGATIVES: ordinary construction, data-only
classes, inheritance without supply, global singletons, and unrelated setters
must not be promoted to S3. The taxonomy labels move with these tests; the
corpus counts do not.

Every case is run through the real pipeline (`analyze_repo` + `classify_report`)
rather than the scanner alone, because the constructor and setter halves are
linked at repository scope and a per-file unit test would not exercise that.
"""

from __future__ import annotations

import pathlib
import sys
import textwrap

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "extractor"))

from extract import analyze_repo  # noqa: E402
from models import FileReport, RepoAggregate, RepoReport  # noqa: E402
from verdict import classify, classify_report  # noqa: E402


def write(repo: pathlib.Path, rel: str, source: str) -> None:
    path = repo / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(textwrap.dedent(source))


def scan(repo: pathlib.Path) -> tuple[RepoReport, list[tuple[str, str]]]:
    report = analyze_repo(repo)
    sites = [(s.kind, s.confidence)
             for fr in report.file_details for s in fr.manual_di_sites]
    return report, sites


def kinds(repo: pathlib.Path) -> list[str]:
    _, sites = scan(repo)
    return [k for k, _ in sites]


class TestConstructorInjection:
    def test_cross_file_constructor_is_s3(self, tmp_path):
        write(tmp_path, "pkg/services.py", """
            class Repo:
                def __init__(self, dsn: str):
                    self.dsn = dsn
                def query(self):
                    return self.dsn

            class Service:
                def __init__(self, repo: Repo):
                    self.repo = repo
                def load(self):
                    return self.repo.query()
        """)
        write(tmp_path, "pkg/main.py", """
            from pkg.services import Repo, Service

            def compose():
                return Service(Repo("sqlite://"))
        """)
        report, sites = scan(tmp_path)
        assert ("constructor_injection", "direct") in sites
        assert classify_report(report).label == "S3"

    def test_local_alias_is_resolved(self, tmp_path):
        write(tmp_path, "pkg/services.py", """
            class Repo:
                def __init__(self, dsn: str):
                    self.dsn = dsn
                def query(self):
                    return self.dsn

            class Service:
                def __init__(self, repo: Repo):
                    self.repo = repo
                def load(self):
                    return self.repo.query()
        """)
        write(tmp_path, "pkg/main.py", """
            from pkg.services import Repo as R, Service as S

            def compose():
                return S(R("sqlite://"))
        """)
        assert "constructor_injection" in kinds(tmp_path)

    def test_keyword_supply_is_supported(self, tmp_path):
        write(tmp_path, "wiring.py", """
            class Repo:
                def __init__(self, dsn: str):
                    self.dsn = dsn
                def query(self):
                    return self.dsn

            class Service:
                def __init__(self, repo: Repo):
                    self.repo = repo
                def load(self):
                    return self.repo.query()
        """)
        write(tmp_path, "main.py", """
            from wiring import Repo, Service

            def compose():
                return Service(repo=Repo("sqlite://"))
        """)
        assert "constructor_injection" in kinds(tmp_path)


class TestSetterInjection:
    def test_cross_file_setter_is_s3(self, tmp_path):
        write(tmp_path, "wiring.py", """
            class Service:
                def __init__(self):
                    self.repo = None
                def set_repo(self, repo):
                    self.repo = repo
        """)
        write(tmp_path, "main.py", """
            from wiring import Service

            class Repo:
                pass

            def compose():
                s = Service()
                s.set_repo(Repo())
                return s
        """)
        report, sites = scan(tmp_path)
        assert ("setter_injection", "direct") in sites
        assert classify_report(report).label == "S3"


class TestAttributeInjection:
    def test_explicit_attribute_assignment_is_heuristic_s3(self, tmp_path):
        write(tmp_path, "main.py", """
            class Holder:
                def __init__(self):
                    self.repo = None

            class Repo:
                def query(self):
                    return "rows"

            def compose():
                holder = Holder()
                holder.repo = Repo()
                return holder.repo.query()
        """)
        report, sites = scan(tmp_path)
        assert ("attribute_injection", "heuristic") in sites
        assert classify_report(report).label == "S3"

    def test_attribute_write_without_use_is_not_injection(self, tmp_path):
        """A plain `obj.attr = X()` that is never used as a collaborator is an
        ordinary attribute write, not injection."""
        write(tmp_path, "main.py", """
            class Holder:
                def __init__(self):
                    self.repo = None

            class Repo:
                def query(self):
                    return "rows"

            def compose():
                holder = Holder()
                holder.repo = Repo()
                return holder
        """)
        assert "attribute_injection" not in kinds(tmp_path)


class TestInterfaceInjection:
    def test_abc_injection_method_is_s3(self, tmp_path):
        write(tmp_path, "main.py", """
            from abc import ABC, abstractmethod

            class Injector(ABC):
                @abstractmethod
                def inject_repo(self, repo):
                    ...

            class Consumer(Injector):
                def inject_repo(self, repo):
                    self.repo = repo

            class Repo:
                pass

            def wire():
                c = Consumer()
                c.inject_repo(Repo())
                return c
        """)
        report, sites = scan(tmp_path)
        assert any(k == "interface_injection" for k, _ in sites)
        assert classify_report(report).label == "S3"

    def test_interface_not_double_counted_as_setter(self, tmp_path):
        write(tmp_path, "main.py", """
            from abc import ABC, abstractmethod

            class Injector(ABC):
                @abstractmethod
                def inject_repo(self, repo):
                    ...

            class Consumer(Injector):
                def inject_repo(self, repo):
                    self.repo = repo

            class Repo:
                pass

            def wire():
                c = Consumer()
                c.inject_repo(Repo())
                return c
        """)
        _, sites = scan(tmp_path)
        locs = [k for k in kinds(tmp_path)]
        assert "interface_injection" in locs
        assert "setter_injection" not in locs


class TestServiceLocatorIsSeparate:
    def test_registry_lookup_is_recorded_but_not_s3(self, tmp_path):
        write(tmp_path, "main.py", """
            REGISTRY = {}

            def get_service(name):
                return REGISTRY.get(name)

            def use():
                return get_service("thing")
        """)
        report, sites = scan(tmp_path)
        assert ("service_locator", "heuristic") in sites
        assert classify_report(report).label == "S1"


class TestNegatives:
    def test_data_class_with_primitives_is_s1(self, tmp_path):
        write(tmp_path, "main.py", """
            class Dto:
                def __init__(self, name: str, count: int):
                    self.name = name
                    self.count = count
        """)
        assert kinds(tmp_path) == []
        assert classify_report(analyze_repo(tmp_path)).label == "S1"

    def test_construction_with_literals_is_s1(self, tmp_path):
        write(tmp_path, "main.py", """
            class Dto:
                def __init__(self, name: str, count: int):
                    self.name = name
                    self.count = count

            def make():
                return Dto("a", 1)
        """)
        assert "constructor_injection" not in kinds(tmp_path)

    def test_inheritance_without_supply_is_s1(self, tmp_path):
        write(tmp_path, "main.py", """
            class Base:
                def __init__(self, name: str):
                    self.name = name
                def render(self):
                    return self.name

            class Child(Base):
                pass
        """)
        assert classify_report(analyze_repo(tmp_path)).label == "S1"

    def test_module_level_singleton_is_s1(self, tmp_path):
        write(tmp_path, "main.py", """
            class Repo:
                def __init__(self, dsn: str):
                    self.dsn = dsn
                def query(self):
                    return self.dsn

            GLOBAL = Repo("sqlite://")
        """)
        assert classify_report(analyze_repo(tmp_path)).label == "S1"

    def test_unrelated_setter_with_literal_is_s1(self, tmp_path):
        write(tmp_path, "main.py", """
            class Widget:
                def __init__(self):
                    self.color = None
                def set_color(self, color):
                    self.color = color

            def paint():
                w = Widget()
                w.set_color("red")
                return w
        """)
        assert "setter_injection" not in kinds(tmp_path)
        assert classify_report(analyze_repo(tmp_path)).label == "S1"

    def test_bare_import_is_s1(self, tmp_path):
        write(tmp_path, "main.py", """
            import dishka
            import dependency_injector
        """)
        assert classify_report(analyze_repo(tmp_path)).label == "S1"


class TestPrecedenceWithForms:
    """The canonical order is S4 > S2 > S3 > S1: the forms do not outrank a
    container, and framework DI outranks application-side wiring."""

    def freport(self, **kw):
        kw.setdefault("path", "app/main.py")
        kw.setdefault("is_test", False)
        return FileReport(**kw)

    def test_framework_di_beats_constructor_form(self):
        files = [self.freport(manual_di_sites=[
            {"kind": "constructor_injection", "line": 1, "col": 0,
             "detail": "x", "evidence_type": "constructor"},
        ])]
        assert classify(RepoAggregate(depends_total=10), files).label == "S2"

    def test_container_beats_constructor_form(self):
        files = [
            self.freport(imported_modules={"dishka"},
                         symbols_used={"FromDishka", "make_async_container"}),
            self.freport(manual_di_sites=[
                {"kind": "constructor_injection", "line": 1, "col": 0,
                 "detail": "x", "evidence_type": "constructor"},
            ]),
        ]
        assert classify(RepoAggregate(depends_total=10), files).label == "S4"

    def test_constructor_form_alone_is_s3(self):
        files = [self.freport(manual_di_sites=[
            {"kind": "constructor_injection", "line": 1, "col": 0,
             "detail": "x", "evidence_type": "constructor"},
        ])]
        assert classify(RepoAggregate(fastapi_app_count=1), files).label == "S3"

    def test_service_locator_alone_is_s1(self):
        files = [self.freport(manual_di_sites=[
            {"kind": "service_locator", "line": 1, "col": 0,
             "detail": "REGISTRY.get(...)", "evidence_type": "service_locator"},
        ])]
        assert classify(RepoAggregate(fastapi_app_count=1), files).label == "S1"
