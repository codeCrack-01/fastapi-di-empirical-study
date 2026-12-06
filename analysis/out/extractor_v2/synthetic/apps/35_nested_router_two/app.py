from fastapi import Depends, FastAPI, APIRouter
def a(): return "a"
def b(): return "b"
leaf = APIRouter()
@leaf.get("/x")
async def x(): return "ok"
mid = APIRouter(); mid.include_router(leaf, prefix="/l", dependencies=[Depends(b)])
app = FastAPI(); app.include_router(mid, prefix="/m", dependencies=[Depends(a)])
