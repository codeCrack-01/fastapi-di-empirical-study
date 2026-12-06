from fastapi import Depends, FastAPI
from fastapi.security import OAuth2PasswordBearer
app = FastAPI()
oauth = OAuth2PasswordBearer(tokenUrl="token")
@app.get("/x")
async def x(token=Depends(oauth)): return token
