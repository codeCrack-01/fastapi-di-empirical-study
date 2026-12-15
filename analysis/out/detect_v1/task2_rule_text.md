# Task 2 rule text

Fetched 2026-12-06 from docs.rs. Text below is verbatim from the rendered source page; tags were stripped and HTML entities decoded.

## zift 0.2.1

URL: https://docs.rs/crate/zift/0.2.1/source/rules/python/fastapi-depends.toml
SHA-256 of extracted text: `daf8ed5d8bf1db94b90b042f47b55b9a47a323ec7cd2e93e2dd2dec6eff16ff6`

```toml
[rule]
id = "py-fastapi-depends"
languages = ["python"]
category = "middleware"
confidence = "medium"
description = "FastAPI Depends(...) used as a parameter default (dependency-injection auth gate)"
# Matches both `token: str = Depends(...)` (typed) and `token = Depends(...)`
# (untyped) parameter defaults. `Depends` is FastAPI's idiomatic way to wire
# auth dependencies (`oauth2_scheme`, `get_current_user`, `require_role`),
# but it's also used for non-auth dependency injection — confidence is
# `medium` and we intentionally emit no rego template (the wrapped callable
# is what encodes the policy, and that needs human or deep-mode review).
query = """
[
  (typed_default_parameter
    value: (call
      function: (identifier) @fn_name)) @match
  (default_parameter
    value: (call
      function: (identifier) @fn_name)) @match
]
"""

[rule.predicates.fn_name]
eq = "Depends"

[[rule.tests]]
input = """
def read_items(token: str = Depends(oauth2_scheme)):
    pass
"""
expect_match = true

[[rule.tests]]
input = """
def read_items(token = Depends(get_current_user)):
    pass
"""
expect_match = true

[[rule.tests]]
input = """
def read_items(token: str = "default"):
    pass
"""
expect_match = false

[[rule.tests]]
input = """
def factory(builder = Builder()):
    pass
"""
expect_match = false
```

## zift 0.1.9

URL: https://docs.rs/crate/zift/0.1.9/source/rules/python/fastapi-depends.toml
SHA-256 of extracted text: `daf8ed5d8bf1db94b90b042f47b55b9a47a323ec7cd2e93e2dd2dec6eff16ff6`

```toml
[rule]
id = "py-fastapi-depends"
languages = ["python"]
category = "middleware"
confidence = "medium"
description = "FastAPI Depends(...) used as a parameter default (dependency-injection auth gate)"
# Matches both `token: str = Depends(...)` (typed) and `token = Depends(...)`
# (untyped) parameter defaults. `Depends` is FastAPI's idiomatic way to wire
# auth dependencies (`oauth2_scheme`, `get_current_user`, `require_role`),
# but it's also used for non-auth dependency injection — confidence is
# `medium` and we intentionally emit no rego template (the wrapped callable
# is what encodes the policy, and that needs human or deep-mode review).
query = """
[
  (typed_default_parameter
    value: (call
      function: (identifier) @fn_name)) @match
  (default_parameter
    value: (call
      function: (identifier) @fn_name)) @match
]
"""

[rule.predicates.fn_name]
eq = "Depends"

[[rule.tests]]
input = """
def read_items(token: str = Depends(oauth2_scheme)):
    pass
"""
expect_match = true

[[rule.tests]]
input = """
def read_items(token = Depends(get_current_user)):
    pass
"""
expect_match = true

[[rule.tests]]
input = """
def read_items(token: str = "default"):
    pass
"""
expect_match = false

[[rule.tests]]
input = """
def factory(builder = Builder()):
    pass
"""
expect_match = false
```

## Comparison

The two extracted rule texts are identical.


## Confirmed semantics from the file

- The query has two alternatives: `typed_default_parameter` and
  `default_parameter`, both with `value: (call function: (identifier) @fn_name)`.
- The predicate is `fn_name eq "Depends"`.
- Therefore it matches a call named exactly `Depends` used as a parameter
  default, whether the parameter is typed or untyped.
- It matches only a bare identifier `Depends`, not `fastapi.Depends` or an
  import alias.
- It does not check that `Depends` was imported from FastAPI; a local function
  named `Depends` also matches.
