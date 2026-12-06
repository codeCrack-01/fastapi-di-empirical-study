from fastapi import Depends, FastAPI
app = FastAPI()
class GetUser:
    def __call__(self): return "u"
get_user = GetUser()
@app.get("/x")
async def x(user=Depends(get_user)): return user
