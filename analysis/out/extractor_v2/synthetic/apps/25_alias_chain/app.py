from typing import Annotated
from fastapi import Depends, FastAPI
app = FastAPI()
def get_user(): return "u"
A = Annotated[str, Depends(get_user)]
B = A
@app.get("/x")
async def x(user: B): return user
