from fastapi import Security, FastAPI
app = FastAPI()
def get_user(): return "u"
@app.get("/x")
async def x(user=Security(get_user)): return user
