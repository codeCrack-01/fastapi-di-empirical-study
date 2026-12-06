from fastapi import Depends, FastAPI, APIRouter
def a(): return "a"
def b(): return "b"
router = APIRouter(dependencies=[Depends(b)])
@router.get("/x", dependencies=[Depends(a)])
async def x(): return "ok"
app = FastAPI(); app.include_router(router)
