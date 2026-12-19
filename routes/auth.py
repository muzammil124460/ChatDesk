from fastapi import APIRouter,Request,Depends
from sqlalchemy.orm import Session

from contoler.auth import login_fun,call_back_google,get_current_user
from db.connection import get_db




auth = APIRouter(prefix="/auth")








@auth.get("/login", name="google_login")
async def login(request: Request):
    return await login_fun(request)

@auth.get("/google/callback", name="google_callback")
async def google_call_back(request : Request,db:Session=Depends(get_db)):
    return await call_back_google(request,db)


@auth.get("/me")
def get_me_user(request:Request):

    return {
        "user": get_current_user(request=request)
    }


