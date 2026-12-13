from fastapi import APIRouter,Request,Depends
from contoler.github_auth import github_log_controller,github_call_back_controller
from sqlalchemy.orm import Session
from db.connection import get_db
from depends.is_authenticated import is_authenticated 
github_route = APIRouter(
   prefix="/auth/github"
)

@github_route.get("/login",)
async def github_login(request: Request):
    return  github_log_controller(request)



# ***** here you have to add is_authentication depend

@github_route.get("/callback")
async def github_call_back(code:str,db:Session =Depends(get_db),user_data = Depends(is_authenticated)):
    return await github_call_back_controller(code,db,user_data)