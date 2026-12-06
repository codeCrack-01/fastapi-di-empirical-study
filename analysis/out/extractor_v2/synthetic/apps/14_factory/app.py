from fastapi import Depends, FastAPI
def create_app():
    app = FastAPI()
    def get_user(): return "u"
    @app.get("/x")
    async def x(user: str = Depends(get_user)): return user
    return app
app = create_app()
