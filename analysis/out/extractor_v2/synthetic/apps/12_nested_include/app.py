from fastapi import Depends, FastAPI, APIRouter
child = APIRouter()
def get_user(): return "u"
@child.get("/x")
async def x(): return "ok"
parent = APIRouter(); parent.include_router(child, prefix="/c")
app = FastAPI(); app.include_router(parent, prefix="/p", dependencies=[Depends(get_user)])
