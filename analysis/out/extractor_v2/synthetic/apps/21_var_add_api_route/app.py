from fastapi import Depends, FastAPI
app = FastAPI()
def a(): return "a"
Auth = Depends(a)
async def x(): return "ok"
app.add_api_route("/x", x, methods=["GET"], dependencies=[Auth])
