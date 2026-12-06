from fastapi import Depends, FastAPI
app = FastAPI()
def get_user(): return "u"
async def x(): return "ok"
app.add_api_route("/x", x, methods=["GET"], dependencies=[Depends(get_user)])
