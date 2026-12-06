from typing import Annotated
from fastapi import Depends
def get_user(): return "u"
UserDep = Annotated[str, Depends(get_user)]
