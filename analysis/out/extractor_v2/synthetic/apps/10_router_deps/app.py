from fastapi import Depends, FastAPI, APIRouter
def r(): return "r"
router = APIRouter(dependencies=[Depends(r)])
def get_user(): return "u"
@router.get("/x")
async def x(): return "ok"
app = FastAPI(); app.include_router(router)
