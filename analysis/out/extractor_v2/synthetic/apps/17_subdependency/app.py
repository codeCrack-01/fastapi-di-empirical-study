from fastapi import Depends, FastAPI
app = FastAPI()
def get_db(): return "db"
def get_user(db=Depends(get_db)): return "u"
@app.get("/x")
async def x(user=Depends(get_user)): return user
