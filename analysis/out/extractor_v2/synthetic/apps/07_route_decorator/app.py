from fastapi import Depends, FastAPI
app = FastAPI()
def get_user(): return "u"
@app.get("/x", dependencies=[Depends(get_user)])
async def x(): return "ok"
