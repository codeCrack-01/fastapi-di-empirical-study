"""conformance_c1c4.py -- gate the c1-c4 arms on their CONSTRUCT PROFILE.

The corpus verdict classifier (verdict.classify_report) answers "which
resolution mechanism does this code use" and returns one of S1-S4. That is
coarser than "which DI spelling was this app built with": all four DI spellings
route through FastAPI's resolver, so the classifier returns S2 for every one of
c1/c2/c3/c4 -- correctly, and uselessly for this experiment.

So this gate checks the thing the spelling study actually varies: which of the
four constructs C1 (Depends) / C2 (Security) / C3 (Annotated[..., Depends]) /
C4 (yield dependency) is PRESENT and which is ABSENT, per arm and per model. A
construct that should be absent but appears is a generator bug -- it would make
two arms differ in a way not under test. The classifier verdict is printed
alongside as context, not gated.

Exit 0 only if every arm's observed profile matches its intent.

Run:  python variants_c1c4/conformance_c1c4.py
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SYNCASYNC = HERE.parent
REPO = SYNCASYNC.parent.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(SYNCASYNC))
sys.path.insert(0, str(REPO / "extractor"))

from extract import analyze_repo  # noqa: E402
from verdict import classify_report  # noqa: E402

import gen_c1c4  # noqa: E402

# profile: (want C1>0, want C2>0, want C3>0, want C4>0). A wanted construct must
# be >0; a construct not wanted must be ==0.
WANT = {
    "zero_di": (False, False, False, False),
    "c1_depends": (True, False, False, False),
    "c2_security": (False, True, False, False),
    "c3_annotated": (True, False, True, False),
    "c4_yield": (True, False, False, True),
}


def observed(model_dir: Path) -> dict:
    rep = analyze_repo(model_dir)
    agg = rep.aggregate
    return {
        "depends": getattr(agg, "depends_total", 0) or 0,
        "security": getattr(agg, "security_total", 0) or 0,
        "annotated": getattr(agg, "annotated_depends_total", 0) or 0,
        "yield": getattr(agg, "yield_dep_total", 0) or 0,
        "verdict": classify_report(rep).label,
    }


def main() -> int:
    print("c1-c4 construct-profile conformance\n")
    print(f"{'arm':<13} {'model':<6} {'C1':>4} {'C2':>4} {'C3':>4} {'C4':>4} "
          f"{'verdict':<8} status")
    print("-" * 64)

    failures = []
    for pattern, model in gen_c1c4.ARMS:
        d = gen_c1c4.APPS / pattern / model
        o = observed(d)
        want = WANT[pattern]
        # c2_security's profile is "C2>0 and C1==0"; but the provider-style arms
        # (c1/c3) legitimately have BOTH depends and, for c3, annotated>0. The
        # gate below encodes exactly that.
        got = (o["depends"] > 0, o["security"] > 0, o["annotated"] > 0, o["yield"] > 0)
        ok = got == want
        print(f"{pattern:<13} {model:<6} {o['depends']:>4} {o['security']:>4} "
              f"{o['annotated']:>4} {o['yield']:>4} {o['verdict']:<8} "
              f"{'ok' if ok else 'MISMATCH'}")
        if not ok:
            failures.append(
                f"{pattern}/{model}: want (depends>0={want[0]}, "
                f"security>0={want[1]}, annotated>0={want[2]}, yield>0={want[3]}) "
                f"got {got}"
            )

    print()
    if failures:
        print(f"FAIL: {len(failures)} arm(s) diverge from their construct profile:")
        for f in failures:
            print(f"  {f}")
        return 1
    print(f"OK: {len(gen_c1c4.ARMS)}/{len(gen_c1c4.ARMS)} arms match their "
          f"construct profile.")
    print("(verdict is context only: all DI spellings classify as S2, which is "
          "expected)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
