from fastapi import APIRouter, Request
from contoler.notion_auth import notion_login_controller,notion_callback_controller
from db.connection import get_db
from sqlalchemy.orm import Session
from fastapi import Depends
from depends.is_authenticated import is_authenticated
notion_route = APIRouter(prefix="/auth/notion")


@notion_route.get("/login")
async def notion_login(request: Request):
    return   notion_login_controller()


# ***** here you have to add is_authentication depend
@notion_route.get("/callback")
async def notion_callback(
    request: Request,
    code: str,
    state: str,
    db: Session = Depends(get_db),
    
):
    return await notion_callback_controller(
        code, db
    )