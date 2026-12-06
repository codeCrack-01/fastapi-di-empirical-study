from fastapi import Depends, FastAPI, APIRouter
def create_app():
    router = APIRouter()
    def get_user(): return "u"
    @router.get("/x")
    async def x(user=Depends(get_user)): return user
    app = FastAPI(); app.include_router(router)
    return app
app = create_app()
