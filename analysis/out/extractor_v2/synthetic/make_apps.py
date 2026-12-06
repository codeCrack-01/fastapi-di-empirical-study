from pathlib import Path
root=Path('analysis/out/extractor_v2/synthetic/apps')
apps={}
def add(name, files): apps[name]=files
add('01_default_param', {'app.py': '''from fastapi import Depends, FastAPI
app = FastAPI()
def get_user(): return "u"
@app.get("/x")
async def x(user: str = Depends(get_user)): return user
'''})
add('02_typed_default', {'app.py': '''from fastapi import Depends, FastAPI
app = FastAPI()
def get_db(): return "db"
@app.get("/x")
def x(db: str = Depends(get_db)): return db
'''})
add('03_security_default', {'app.py': '''from fastapi import Security, FastAPI
app = FastAPI()
def get_user(): return "u"
@app.get("/x")
async def x(user=Security(get_user)): return user
'''})
add('04_inline_annotated', {'app.py': '''from typing import Annotated
from fastapi import Depends, FastAPI
app = FastAPI()
def get_user(): return "u"
@app.get("/x")
async def x(user: Annotated[str, Depends(get_user)]): return user
'''})
add('05_alias_same_file', {'app.py': '''from typing import Annotated
from fastapi import Depends, FastAPI
app = FastAPI()
def get_user(): return "u"
UserDep = Annotated[str, Depends(get_user)]
@app.get("/x")
async def x(user: UserDep): return user
'''})
add('06_alias_other_file', {'app.py': '''from fastapi import FastAPI
from deps import UserDep
app = FastAPI()
@app.get("/x")
async def x(user: UserDep): return user
''', 'deps.py': '''from typing import Annotated
from fastapi import Depends
def get_user(): return "u"
UserDep = Annotated[str, Depends(get_user)]
'''})
add('07_route_decorator', {'app.py': '''from fastapi import Depends, FastAPI
app = FastAPI()
def get_user(): return "u"
@app.get("/x", dependencies=[Depends(get_user)])
async def x(): return "ok"
'''})
add('08_route_var', {'app.py': '''from fastapi import Depends, FastAPI
app = FastAPI()
def get_user(): return "u"
UserAuth = Depends(get_user)
@app.get("/x", dependencies=[UserAuth])
async def x(): return "ok"
'''})
add('09_add_api_route', {'app.py': '''from fastapi import Depends, FastAPI
app = FastAPI()
def get_user(): return "u"
async def x(): return "ok"
app.add_api_route("/x", x, methods=["GET"], dependencies=[Depends(get_user)])
'''})
add('10_router_deps', {'app.py': '''from fastapi import Depends, FastAPI, APIRouter
router = APIRouter(dependencies=[Depends(lambda: "r")])
def get_user(): return "u"
@router.get("/x")
async def x(): return "ok"
app = FastAPI(); app.include_router(router)
'''})
add('11_include_deps', {'app.py': '''from fastapi import Depends, FastAPI, APIRouter
router = APIRouter()
def get_user(): return "u"
@router.get("/x")
async def x(): return "ok"
app = FastAPI(); app.include_router(router, prefix="/p", dependencies=[Depends(get_user)])
'''})
add('12_nested_include', {'app.py': '''from fastapi import Depends, FastAPI, APIRouter
child = APIRouter()
def get_user(): return "u"
@child.get("/x")
async def x(): return "ok"
parent = APIRouter(); parent.include_router(child, prefix="/c")
app = FastAPI(); app.include_router(parent, prefix="/p", dependencies=[Depends(get_user)])
'''})
add('13_app_deps', {'app.py': '''from fastapi import Depends, FastAPI
def get_user(): return "u"
app = FastAPI(dependencies=[Depends(get_user)])
@app.get("/x")
async def x(): return "ok"
'''})
add('14_factory', {'app.py': '''from fastapi import Depends, FastAPI
def create_app():
    app = FastAPI()
    def get_user(): return "u"
    @app.get("/x")
    async def x(user: str = Depends(get_user)): return user
    return app
app = create_app()
'''})
add('15_module_depends', {'app.py': '''import fastapi
app = fastapi.FastAPI()
def get_user(): return "u"
@app.get("/x")
async def x(user=fastapi.Depends(get_user)): return user
'''})
add('16_callable_class', {'app.py': '''from fastapi import Depends, FastAPI
app = FastAPI()
class GetUser:
    def __call__(self): return "u"
get_user = GetUser()
@app.get("/x")
async def x(user=Depends(get_user)): return user
'''})
add('17_subdependency', {'app.py': '''from fastapi import Depends, FastAPI
app = FastAPI()
def get_db(): return "db"
def get_user(db=Depends(get_db)): return "u"
@app.get("/x")
async def x(user=Depends(get_user)): return user
'''})
add('18_alias_router', {'app.py': '''from typing import Annotated
from fastapi import Depends, FastAPI, APIRouter
def get_user(): return "u"
UserDep = Annotated[str, Depends(get_user)]
router = APIRouter()
@router.get("/x")
async def x(user: UserDep): return user
app = FastAPI(); app.include_router(router, prefix="/a")
'''})
add('19_decorator_and_param', {'app.py': '''from fastapi import Depends, FastAPI
app = FastAPI()
def a(): return "a"
def b(): return "b"
@app.get("/x", dependencies=[Depends(a)])
async def x(v=Depends(b)): return v
'''})
add('20_app_router', {'app.py': '''from fastapi import Depends, FastAPI, APIRouter
def a(): return "a"
def b(): return "b"
router = APIRouter(dependencies=[Depends(b)])
@router.get("/x")
async def x(): return "ok"
app = FastAPI(dependencies=[Depends(a)]); app.include_router(router)
'''})
add('21_var_add_api_route', {'app.py': '''from fastapi import Depends, FastAPI
app = FastAPI()
def a(): return "a"
Auth = Depends(a)
async def x(): return "ok"
app.add_api_route("/x", x, methods=["GET"], dependencies=[Auth])
'''})
add('22_oauth_instance', {'app.py': '''from fastapi import Depends, FastAPI
from fastapi.security import OAuth2PasswordBearer
app = FastAPI()
oauth = OAuth2PasswordBearer(tokenUrl="token")
@app.get("/x")
async def x(token=Depends(oauth)): return token
'''})
add('23_annotated_security', {'app.py': '''from typing import Annotated
from fastapi import Security, FastAPI
app = FastAPI()
def get_user(): return "u"
@app.get("/x")
async def x(user: Annotated[str, Security(get_user)]): return user
'''})
add('24_multi', {'app.py': '''from fastapi import Depends, FastAPI
app = FastAPI()
def a(): return "a"
def b(): return "b"
@app.get("/x")
async def x(x=Depends(a), y=Depends(b)): return x+y
'''})
add('25_alias_chain', {'app.py': '''from typing import Annotated
from fastapi import Depends, FastAPI
app = FastAPI()
def get_user(): return "u"
A = Annotated[str, Depends(get_user)]
B = A
@app.get("/x")
async def x(user: B): return user
'''})
add('26_import_prefix', {'app.py': '''from fastapi import FastAPI, APIRouter
from sub.router import router
app = FastAPI(); app.include_router(router, prefix="/p")
''', 'sub/__init__.py': '', 'sub/router.py': '''from fastapi import APIRouter, Depends
def get_user(): return "u"
router = APIRouter()
@router.get("/x")
async def x(user=Depends(get_user)): return user
'''})
add('27_factory_router', {'app.py': '''from fastapi import Depends, FastAPI, APIRouter
def create_app():
    router = APIRouter()
    def get_user(): return "u"
    @router.get("/x")
    async def x(user=Depends(get_user)): return user
    app = FastAPI(); app.include_router(router)
    return app
app = create_app()
'''})
add('28_fastapi_security', {'app.py': '''import fastapi
app = fastapi.FastAPI()
def get_user(): return "u"
@app.get("/x")
async def x(user=fastapi.Security(get_user)): return user
'''})
add('29_callable_class_init', {'app.py': '''from fastapi import Depends, FastAPI
app = FastAPI()
def get_db(): return "db"
class Service:
    def __init__(self, db=Depends(get_db)): self.db = db
    def __call__(self): return self.db
service = Service()
@app.get("/x")
async def x(v=Depends(service)): return v
'''})
add('30_route_and_router', {'app.py': '''from fastapi import Depends, FastAPI, APIRouter
def a(): return "a"
def b(): return "b"
router = APIRouter(dependencies=[Depends(b)])
@router.get("/x", dependencies=[Depends(a)])
async def x(): return "ok"
app = FastAPI(); app.include_router(router)
'''})
# unresolved-style
add('31_loop_routes', {'app.py': '''from fastapi import FastAPI
app = FastAPI()
def make(path):
    @app.get(path)
    async def x(): return "ok"
    return x
for p in ["/a", "/b"]:
    make(p)
'''})
add('32_getattr_route', {'app.py': '''from fastapi import FastAPI
app = FastAPI()
def x(): return "ok"
getattr(app, "get")("/x")(x)
'''})
add('33_conditional_mount', {'app.py': '''from fastapi import Depends, FastAPI, APIRouter
flag = True
def a(): return "a"
router = APIRouter()
@router.get("/x")
async def x(): return "ok"
app = FastAPI()
if flag:
    app.include_router(router, dependencies=[Depends(a)])
'''})
add('34_alias_import_star', {'app.py': '''from fastapi import FastAPI
from deps import UserDep
app = FastAPI()
@app.get("/x")
async def x(user: UserDep): return user
''', 'deps.py': '''from typing import Annotated
from fastapi import Depends
def get_user(): return "u"
UserDep = Annotated[str, Depends(get_user)]
'''})
add('35_nested_router_two', {'app.py': '''from fastapi import Depends, FastAPI, APIRouter
def a(): return "a"
def b(): return "b"
leaf = APIRouter()
@leaf.get("/x")
async def x(): return "ok"
mid = APIRouter(); mid.include_router(leaf, prefix="/l", dependencies=[Depends(b)])
app = FastAPI(); app.include_router(mid, prefix="/m", dependencies=[Depends(a)])
'''})
add('36_add_api_route_multi', {'app.py': '''from fastapi import Depends, FastAPI
app = FastAPI()
def a(): return "a"
def b(): return "b"
async def x(): return "ok"
app.add_api_route("/x", x, methods=["GET", "POST"], dependencies=[Depends(a), Depends(b)])
'''})
for name, files in apps.items():
    d=root/name; d.mkdir(parents=True, exist_ok=True)
    for rel, code in files.items():
        p=d/rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(code)
print(len(apps))
