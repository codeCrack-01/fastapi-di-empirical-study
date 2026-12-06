from fastapi import Depends, FastAPI
app = FastAPI()
def get_user(): return "u"
@app.get("/x")
async def x(user: str = Depends(get_user)): return user
