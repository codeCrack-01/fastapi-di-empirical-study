from fastapi import Depends, FastAPI, APIRouter
router = APIRouter()
def get_user(): return "u"
@router.get("/x")
async def x(): return "ok"
app = FastAPI(); app.include_router(router, prefix="/p", dependencies=[Depends(get_user)])
