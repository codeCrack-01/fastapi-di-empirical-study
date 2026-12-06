from fastapi import APIRouter
router = APIRouter()
@router.get("/x")
async def x(): return "ok"
