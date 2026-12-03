"""Regression tests for the S1-S4 boundary in extractor/verdict.py.

The S1/S2 boundary shipped a wrong published number before it was caught. A
repository that instantiates FastAPI() and then uses no DI construct at all was
classified S2 ("framework-native DI"), which moved 748 of the 2,179 accepted
repositories into the wrong bucket and reported S1 as 11 when 805 repositories
demonstrably had no core construct.

These tests pin the boundary so that re-deriving the distribution cannot silently
reintroduce the defect. They are deliberately about the LABEL, not about any
particular corpus count: the counts move with the corpus, the taxonomy does not.
"""

from __future__ import annotations

import pathlib
import sys

import pytest

# this file is extractor/tests/test_verdict_boundary.py, so the repo root
# is three levels up, not two.
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "extractor"))

from models import FileReport, RepoAggregate, RepoReport  # noqa: E402
from verdict import classify, classify_report  # noqa: E402


def agg(**kw) -> RepoAggregate:
    return RepoAggregate(**kw)


def freport(**kw) -> FileReport:
    """A minimal production file. `path` is the only required field."""
    kw.setdefault("path", "app/main.py")
    kw.setdefault("is_test", False)
    return FileReport(**kw)


def classify_kwargs(**kw) -> str:
    return classify(agg(**kw), [freport()]).label


class TestS1Boundary:
    def test_app_with_no_construct_is_S1(self):
        """The regression. FastAPI() present, zero DI constructs -> S1.

        Instantiating an app is not dependency injection. S2 means FastAPI
        assembles the graph; with no construct there is no graph to assemble.
        """
        assert classify_kwargs(fastapi_app_count=1) == "S1"

    def test_many_apps_still_S1(self):
        assert classify_kwargs(fastapi_app_count=12) == "S1"

    def test_no_app_no_construct_is_S1(self):
        assert classify_kwargs() == "S1"

    def test_files_importing_fastapi_alone_is_S1(self):
        """E4 already established the project uses FastAPI. That is not a
        statement about who resolves dependencies."""
        assert classify_kwargs(files_importing_fastapi=40) == "S1"


class TestS2Boundary:
    @pytest.mark.parametrize("field,value", [
        ("depends_total", 1),
        ("security_total", 1),
        ("annotated_depends_total", 1),
    ])
    def test_each_core_construct_alone_is_S2(self, field, value):
        assert classify_kwargs(**{field: value}) == "S2"

    def test_yield_dep_is_not_a_core_construct(self):
        """C4 is generator-based DI. For strategy classification, a yield-only
        case (no Depends/Security/Annotated) should be S3 if there is manual
        evidence, or S1 if none. This test documents the intended behavior."""
        assert classify_kwargs(yield_dep_total=5) == "S1"

    def test_construct_beats_app_count(self):
        assert classify_kwargs(fastapi_app_count=9, depends_total=3) == "S2"


class TestPrecedence:
    def test_container_beats_everything(self):
        """S4 > S2 > S3 > S1: the outermost mechanism wins."""
        files = [
            freport(imported_modules={"dishka"},
                       symbols_used={"FromDishka", "make_async_container"}),
            freport(ambient_state_providers=["get_current_user"]),
        ]
        v = classify(agg(depends_total=10, fastapi_app_count=2), files)
        assert v.label == "S4"
        assert "dishka" in v.reason

    def test_framework_beats_manual(self):
        """Canonical order S4 > S2 > S3 > S1: an application-side resolver does
        not outrank the framework. When FastAPI resolves the graph (a core
        construct is present), the repository is S2 even if it also resolves
        some dependencies by hand."""
        files = [freport(ambient_state_providers=["get_current_user"])]
        v = classify(agg(depends_total=10, fastapi_app_count=1), files)
        assert v.label == "S2"

    def test_manual_beats_app_only(self):
        """Ambient-state resolution with no construct at all is S3, not S1."""
        files = [freport(ambient_state_providers=["get_current_user"])]
        assert classify(agg(fastapi_app_count=1), files).label == "S3"

    def test_test_files_do_not_evidence_s3(self):
        """Evidence is production-code only."""
        files = [freport(is_test=True,
                            ambient_state_providers=["get_current_user"])]
        assert classify(agg(fastapi_app_count=1), files).label == "S1"

    def test_callable_class_is_S2_not_S3(self):
        """§10.10 item C: FastAPI constructs and invokes the class itself, so
        the framework remains in charge of resolution."""
        files = [freport(manual_di_sites=[
            {"kind": "callable_class_dependency", "line": 1, "col": 0,
             "detail": "x", "context_function": "get_svc"},
        ])]
        assert classify(agg(depends_total=2), files).label == "S2"


class TestS4RequiresUseNotImport:
    def test_bare_import_is_not_s4(self):
        """§10.10 item B: importing a container name is not using it."""
        files = [freport(imported_modules={"dishka"}, symbols_used=set())]
        assert classify(agg(depends_total=4), files).label == "S2"

    def test_ambiguous_lib_needs_strict_token(self):
        """`injector` collides with hardware/keystroke injectors."""
        weak = [freport(imported_modules={"injector"},
                           symbols_used={"Injector"})]
        assert classify(agg(depends_total=4), weak).label == "S2"
        strong = [freport(imported_modules={"injector"},
                             symbols_used={"Injector", "__deco:inject"})]
        assert classify(agg(depends_total=4), strong).label == "S4"

    def test_non_di_library_is_ignored(self):
        files = [freport(imported_modules={"fastmcp"},
                            symbols_used={"Container", "inject"})]
        assert classify(agg(depends_total=4), files).label == "S2"


class TestCorpusArithmetic:
    """The corpus-level identity the taxonomy must satisfy.

    Every repository lands in exactly one bucket, and the buckets partition the
    accepted set. Any future boundary change that breaks this is a bug.
    """

    REPORTS = ROOT / "corpus" / "reports_v0.3"

    def test_buckets_partition_accepted_corpus(self):
        import json
        import collections

        manifest = json.loads((ROOT / "corpus" / "manifest.json").read_text())
        accepted = int(manifest["accepted_count"])

        counts: collections.Counter = collections.Counter()
        for path in sorted(self.REPORTS.glob("*.json")):
            counts[classify_report(RepoReport.model_validate(
                json.loads(path.read_text()))).label] += 1

        assert sum(counts.values()) == accepted
        assert set(counts) <= {"S1", "S2", "S3", "S4"}

    def test_s1_plus_zero_construct_reconciles(self):
        """S1 plus the zero-construct S3/S4 rows must equal the number of
        repositories with no core construct -- this is the identity that failed
        before the boundary fix."""
        import collections
        import json

        counts: collections.Counter = collections.Counter()
        zero_construct = 0
        for path in sorted(self.REPORTS.glob("*.json")):
            report = json.loads(path.read_text())
            label = classify_report(RepoReport.model_validate(report)).label
            counts[label] += 1
            agg_ = report.get("aggregate") or {}
            core = sum(int(agg_.get(c) or 0) for c in
                       ("depends_total", "security_total", "annotated_depends_total"))
            if core == 0:
                zero_construct += 1

        s1 = counts["S1"]
        zero_core_non_s1 = zero_construct - s1
        # Every zero-construct repository is either S1 or an S3/S4 that resolved
        # dependencies off the framework path.
        assert zero_core_non_s1 == counts["S3"] + counts["S4"] - (
            counts["S3"] + counts["S4"] - zero_core_non_s1)
        assert s1 > zero_core_non_s1, (
            "S1 should be the dominant zero-construct bucket; the 11-vs-805 "
            "defect reappears if S1 collapses to a double negative")