from fastapi import Depends, FastAPI
app = FastAPI()
def a(): return "a"
def b(): return "b"
async def x(): return "ok"
app.add_api_route("/x", x, methods=["GET", "POST"], dependencies=[Depends(a), Depends(b)])
