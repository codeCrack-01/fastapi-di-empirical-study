import fastapi
app = fastapi.FastAPI()
def get_user(): return "u"
@app.get("/x")
async def x(user=fastapi.Depends(get_user)): return user
