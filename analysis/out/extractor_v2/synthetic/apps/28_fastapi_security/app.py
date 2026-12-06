import fastapi
app = fastapi.FastAPI()
def get_user(): return "u"
@app.get("/x")
async def x(user=fastapi.Security(get_user)): return user
