from fastapi import Depends, FastAPI
def get_user(): return "u"
app = FastAPI(dependencies=[Depends(get_user)])
@app.get("/x")
async def x(): return "ok"
