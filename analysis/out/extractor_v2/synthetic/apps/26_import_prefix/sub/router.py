from fastapi import APIRouter, Depends
def get_user(): return "u"
router = APIRouter()
@router.get("/x")
async def x(user=Depends(get_user)): return user
