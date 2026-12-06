from typing import Annotated
from fastapi import Depends, FastAPI, APIRouter
def get_user(): return "u"
UserDep = Annotated[str, Depends(get_user)]
router = APIRouter()
@router.get("/x")
async def x(user: UserDep): return user
app = FastAPI(); app.include_router(router, prefix="/a")
