# Provider instance split

- Distinct class/callable-object instances: **12** across **9** definitions.
- Supplementary lru_cache_wrapper instances: **2**.
- Full split labelling sheet rows: **71** (57 function definitions + 2 lru_cache_wrapper definitions + 12 class/callable instances).
- Instances whose definition has a rejection-behaviour difference: **2 rows in 1 definition**.
- Definition(s) split for rejection difference: `Garrettc123__APEX-AI-ENGINE` `HTTPBearer` (D006).

`task_a_provider_instances.csv` is the focused instance sheet for `provider_kind` in {class, callable_object}. `task_a_lru_cache_wrappers.csv` lists the two lru_cache_wrapper objects separately. `task_a_provider_labelling_sheet_split.csv` is the 71-row labelling sheet with class/callable rows split before labelling; `is_authorization` is empty.

Rejection-difference evidence: in Garrettc123__APEX-AI-ENGINE the two HTTPBearer instances have auto_error=True and auto_error=False. The installed HTTPBearer.__call__ raises HTTP 403 when auto_error=True and returns None when auto_error=False, at `venv/lib/python3.12/site-packages/fastapi/security/http.py:307-320` in that application environment.
