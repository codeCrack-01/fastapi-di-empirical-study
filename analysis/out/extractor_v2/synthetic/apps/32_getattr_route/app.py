from fastapi import FastAPI
app = FastAPI()
def x(): return "ok"
getattr(app, "get")("/x")(x)
