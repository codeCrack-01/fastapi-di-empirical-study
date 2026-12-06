from fastapi import Depends, FastAPI, APIRouter
flag = True
def a(): return "a"
router = APIRouter()
@router.get("/x")
async def x(): return "ok"
app = FastAPI()
if flag:
    app.include_router(router, dependencies=[Depends(a)])
