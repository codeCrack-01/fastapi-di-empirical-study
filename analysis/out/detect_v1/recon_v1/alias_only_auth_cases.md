# Alias-only authorization cases

Candidates: 5616; selected: 3; seed 42. Mechanical selection, no interpretation.

## VeryShuu__portal

- file: `backend/app/api/learning/admin_courses.py`
- line: 548
- handler: `enroll_participants_bulk`
- alias providers: require_learning_admin
- snippet: `async def enroll_participants_bulk(`

## restujatisaputro__kasta

- file: `apps/api/src/kasta_api/modules/auth/router.py`
- line: 84
- handler: `request_verification`
- alias providers: get_auth_service
- snippet: `async def request_verification(`

## jm-sky__career-hub

- file: `backend/app/modules/users/router.py`
- line: 75
- handler: `get_current_user_info`
- alias providers: get_current_user
- snippet: `async def get_current_user_info(`

