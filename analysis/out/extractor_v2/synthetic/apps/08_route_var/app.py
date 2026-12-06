from fastapi import Depends, FastAPI
app = FastAPI()
def get_user(): return "u"
UserAuth = Depends(get_user)
@app.get("/x", dependencies=[UserAuth])
async def x(): return "ok"
