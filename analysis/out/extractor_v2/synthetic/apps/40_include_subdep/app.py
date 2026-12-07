from fastapi import Depends, FastAPI, APIRouter
router = APIRouter()
def b(): return "b"
def a(x=Depends(b)): return x
@router.get("/x")
async def x(): return "ok"
app = FastAPI()
app.include_router(router, dependencies=[Depends(a)])
