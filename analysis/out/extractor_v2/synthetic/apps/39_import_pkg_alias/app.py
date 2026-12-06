from fastapi import Depends, FastAPI
import pkg.hub as h
def auth(): return "a"
app = FastAPI()
app.include_router(h.router, dependencies=[Depends(auth)])
