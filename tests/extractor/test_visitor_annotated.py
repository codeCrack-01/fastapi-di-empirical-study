"""
tests/extractor/test_visitor_annotated.py — regression tests for C3
(`Annotated[..., Depends]`) detection.

Why this file exists
--------------------
`extractor/visitor.py` recorded every `Annotated[..., Depends]` used as a
*function parameter annotation* twice. Two code paths appended the same AST node
to `report.annotated_depends`:

  1. `_check_annotation_for_annotated_depends`, called per positional and
     keyword-only argument from `_extract_signature_depends`, and
  2. the generic `visit_Subscript`, which reaches the same node through
     `generic_visit`.

The result was 10,763 duplicate sites across the accepted corpus — 46% of every
C3 record — inflating C3 call counts from 12,478 to 23,241. The type-alias form
(`Dep = Annotated[X, Depends(g)]`) was never double-counted, because only
`visit_Subscript` fires for it, which is why the error looked inconsistent
across repositories.

Repository-level prevalence was unaffected: a repository with at least one
duplicate still has at least one real site, so C3 stayed at 384 repositories
(17.6%). The call counts and the median were wrong.

The fix removed path 1. `visit_Subscript` is strictly more general (it also
covers the alias form) and carries the same `_annotated_imported` guard, so
nothing is lost. These tests pin all three spellings so the duplication cannot
return from either direction.
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

import pytest

EXTRACTOR = Path(__file__).resolve().parents[2] / "extractor"
if str(EXTRACTOR) not in sys.path:
    sys.path.insert(0, str(EXTRACTOR))

from visitor import FastAPIVisitor  # noqa: E402


PREAMBLE = (
    "from typing import Annotated\n"
    "from fastapi import Depends, FastAPI\n"
    "app = FastAPI()\n"
)


def annotated_count(source: str) -> tuple[int, list[int]]:
    tree = ast.parse(source)
    visitor = FastAPIVisitor(Path("t.py"))
    visitor.visit(tree)
    sites = visitor.report.annotated_depends
    return len(sites), [s.line for s in sites]


def provider(name: str) -> str:
    return f"def {name}():\n    return 1\n"


class TestNoDoubleCount:
    def test_parameter_annotation_counted_once(self):
        src = PREAMBLE + provider("g") + (
            "@app.get('/')\n"
            "def read(u: Annotated[str, Depends(g)]):\n"
            "    return u\n"
        )
        count, _ = annotated_count(src)
        assert count == 1, "a parameter annotation must be recorded exactly once"

    def test_multiple_parameters_each_counted_once(self):
        src = PREAMBLE + provider("x") + provider("y") + (
            "@app.get('/')\n"
            "def read(\n"
            "    a: Annotated[str, Depends(x)],\n"
            "    b: Annotated[int, Depends(y)],\n"
            "):\n"
            "    return a, b\n"
        )
        count, _ = annotated_count(src)
        assert count == 2, "two annotated parameters must yield two sites, not four"

    def test_keyword_only_parameter_counted_once(self):
        src = PREAMBLE + provider("g") + (
            "@app.get('/')\n"
            "def read(*, u: Annotated[str, Depends(g)]):\n"
            "    return u\n"
        )
        count, _ = annotated_count(src)
        assert count == 1

    def test_type_alias_counted_once(self):
        # The alias form was never affected by the bug; pin it so the fix does
        # not regress it into zero now that path 1 is gone.
        src = PREAMBLE + provider("g") + (
            "Dep = Annotated[str, Depends(g)]\n"
            "@app.get('/')\n"
            "def read(u: Dep):\n"
            "    return u\n"
        )
        count, _ = annotated_count(src)
        assert count == 1

    def test_mixed_param_and_alias_each_counted_once(self):
        src = PREAMBLE + provider("g") + provider("h") + (
            "Dep = Annotated[str, Depends(g)]\n"
            "@app.get('/')\n"
            "def read(u: Dep, v: Annotated[int, Depends(h)]):\n"
            "    return u, v\n"
        )
        count, _ = annotated_count(src)
        assert count == 2

    def test_annotated_without_depends_not_counted(self):
        src = PREAMBLE + (
            "@app.get('/')\n"
            "def read(u: Annotated[str, 'meta']):\n"
            "    return u\n"
        )
        count, _ = annotated_count(src)
        assert count == 0

    def test_sites_are_unique_by_position(self):
        src = PREAMBLE + provider("g") + (
            "@app.get('/')\n"
            "def read(\n"
            "    a: Annotated[str, Depends(g)],\n"
            "    b: Annotated[int, Depends(g)],\n"
            "):\n"
            "    return a, b\n"
        )
        count, lines = annotated_count(src)
        assert count == 2
        assert len(set(lines)) == 2, "no two sites may share a line"


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v"]))
