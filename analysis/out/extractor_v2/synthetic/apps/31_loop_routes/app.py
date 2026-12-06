from fastapi import FastAPI
app = FastAPI()
def make(path):
    @app.get(path)
    async def x(): return "ok"
    return x
for p in ["/a", "/b"]:
    make(p)
