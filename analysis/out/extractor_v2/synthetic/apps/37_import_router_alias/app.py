from fastapi import Depends, FastAPI
from hub import router as hub_router
def auth(): return "a"
app = FastAPI()
app.include_router(hub_router, dependencies=[Depends(auth)])
