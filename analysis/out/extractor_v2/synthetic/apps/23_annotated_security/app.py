from typing import Annotated
from fastapi import Security, FastAPI
app = FastAPI()
def get_user(): return "u"
@app.get("/x")
async def x(user: Annotated[str, Security(get_user)]): return user
