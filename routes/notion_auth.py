import secrets

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from contoler.notion_auth import (
    notion_callback_controller,
    notion_login_controller,
    notion_logout_controller,
)
from db.connection import get_db
from db.user import User
from depends.is_authenticated import is_authenticated

notion_route = APIRouter(prefix="/auth/notion")


@notion_route.get("/login")
async def notion_login():
    state = secrets.token_urlsafe(32)
    response = notion_login_controller(state)
    response.set_cookie(
        "notion_state", state, max_age=600, httponly=True, samesite="lax"
    )
    return response


@notion_route.get("/callback")
async def notion_callback(
    request: Request,
    code: str,
    state: str,
    db: Session = Depends(get_db),
    user_data = Depends(is_authenticated)
):
    print("cookie mili:", "notion_state" in request.cookies)
    if state != request.cookies.get("notion_state"):
        raise HTTPException(400, "Invalid state")

    return await notion_callback_controller(code, db, user_data)


@notion_route.get("/status")
async def notion_status(
    db: Session = Depends(get_db),
    user_data=Depends(is_authenticated),
):
    user = db.query(User).filter(User.id == int(user_data["id"])).first()
    return {"connected": bool(user and user.notion_access_token)}


@notion_route.post("/logout")
async def notion_logout(
    db: Session = Depends(get_db),
    user_data=Depends(is_authenticated),
):
    return notion_logout_controller(db, user_data)