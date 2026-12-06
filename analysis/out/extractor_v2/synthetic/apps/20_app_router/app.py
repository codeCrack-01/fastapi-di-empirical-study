from fastapi import Depends, FastAPI, APIRouter
def a(): return "a"
def b(): return "b"
router = APIRouter(dependencies=[Depends(b)])
@router.get("/x")
async def x(): return "ok"
app = FastAPI(dependencies=[Depends(a)]); app.include_router(router)
