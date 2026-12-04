# Task 1 - alias-declared handler reconciliation

- Handlers with a type-alias dependency: **11,226**.
- Handlers whose only alias-declared dependency is another alias construct: **206**.
- True alias-declared union (type alias or other alias construct): **11,432**.
- Old summary also counted direct `Annotated[...]`/`Security(...)` handlers with no alias construct: **203**.
- Old summary total: **11,635** = 11,226 + 206 + 203.

So 11,226 is the type-alias subset, not the whole alias-declared set. The corrected alias-declared count is 11,432; the old 11,635 figure mixed in direct Annotated/Security handlers.
