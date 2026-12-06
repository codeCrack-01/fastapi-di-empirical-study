from fastapi import Depends, FastAPI
import hub
def auth(): return "a"
app = FastAPI()
app.include_router(hub.router, dependencies=[Depends(auth)])
