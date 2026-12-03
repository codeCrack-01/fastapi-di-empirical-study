"""analysis/di_vocab.py — the single source of truth for DI container vocabulary.

Amendment 2 (2026-09-29). This module exists because the pipeline had two
different external-container vocabularies, defined in two files, that had drifted:

  * `render_census_inputs.DI_LIBS`      11 names -> wrote the census `di_lib_hits`
  * `build_review_workbooks.CANDIDATE_LIBS` 29 names -> found Arm 2a candidates

Because the frame filter read the narrow `di_lib_hits` while the candidate search
read the wide set, a repository could be a confirmed S4 candidate in Arm 2a and a
"detected zero-DI" negative in the Arm 1 false-negative frame at the same time.
`dzhalaevd/Donatello` (135 stars, uses `dishka.integrations.fastapi`) was exactly
that case: it carries zero FastAPI `Depends`, so the construct scanner scored it
zero-DI, and because `dishka` was absent from the narrow set it landed in the
frame whose entire purpose is to find DI the scanner missed.

The union below is the vocabulary the pre-registration was written against. It
reproduces the registered Arm 2a frame hash `e1f34ea893fb2cde` exactly, which is
the evidence that the union — not either drifted list — is the intended set.

Scope note: this is a lexical recall filter, not a classifier. A hit means "this
repository imports a package whose name appears in the DI-container vocabulary",
which is a candidate signal for S4. It does not establish that the import is part
of a FastAPI request path; that adjudication is Arm 2a's job, by design.
"""

EXTERNAL_DI_LIBS: frozenset[str] = frozenset({
    # Containers and injector frameworks.
    "dependency_injector", "injector", "punq", "lagom", "wireup", "kink",
    "dishka", "aioinject", "asyncdi", "asgi_container", "python_dependency_injector",
    # Small / framework-adjacent injector shims.
    "fastapi_injector", "flask_injector", "pyioc", "ioccontainer", "ioclib",
    "kani", "solitary", "servicemanager", "thiriy", "morango", "fluid",
    "cervantes", "decopatch", "antidote", "wired", "svcs",
    # Deliberately noisy generic names. Retained from the original Arm 2a
    # vocabulary: they are weak signals, and Arm 2a exists to adjudicate them.
    "inject", "di", "svc",
})

# There is deliberately no second, stricter list. An earlier draft of this fix
# split the vocabulary into "strong" and "weak generic" sets to keep `di`/`svc`
# out of the frame; measured over the 2179-repo corpus the two sets select
# identical frames, so the split bought nothing while recreating the precise
# failure mode this module exists to prevent.

# Modules that make a repo a *candidate* for human review. Context-local plumbing
# (asyncio, logging, HTTP clients) is deliberately absent: it carries no signal
# about dependency injection, and its presence in a triage hint only invited
# raters to call S3/S4 on repos with no injection at all.
CONTEXT_SIGNAL_LIBS: frozenset[str] = frozenset({
    "starlette", "requests", "httpx", "aiohttp",
})

INTERESTING_LIBS: frozenset[str] = EXTERNAL_DI_LIBS | CONTEXT_SIGNAL_LIBS


def top_level(module: str) -> str:
    """Normalise an import path to the distribution segment we match on."""
    return str(module).split(".")[0]
