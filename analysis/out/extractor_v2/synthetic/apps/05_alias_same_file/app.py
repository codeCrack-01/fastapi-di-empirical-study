from typing import Annotated
from fastapi import Depends, FastAPI
app = FastAPI()
def get_user(): return "u"
UserDep = Annotated[str, Depends(get_user)]
@app.get("/x")
async def x(user: UserDep): return user
