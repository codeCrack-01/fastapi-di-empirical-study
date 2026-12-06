from fastapi import FastAPI
from deps import UserDep
app = FastAPI()
@app.get("/x")
async def x(user: UserDep): return user
