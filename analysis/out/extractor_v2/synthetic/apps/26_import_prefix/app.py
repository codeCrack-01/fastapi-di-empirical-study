from fastapi import FastAPI, APIRouter
from sub.router import router
app = FastAPI(); app.include_router(router, prefix="/p")
