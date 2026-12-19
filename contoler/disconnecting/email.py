from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from db.connection import get_db
from db.user import User
from depends.is_authenticated import is_authenticated

router = APIRouter(prefix="/google", tags=["Google"])

# In names ko apne login wali cookies ke naam se badal do
AUTH_COOKIES = ["access_token", "refresh_token"]


def clear_auth_cookies(response: Response):
    for name in AUTH_COOKIES:
        response.delete_cookie(
            key=name,
            path="/",
            httponly=True,
            secure=True,
            samesite="lax",
        )


@router.delete("/disconnect")
def disconnect_google(
    response: Response,
    db: Session = Depends(get_db),
    current_user=Depends(is_authenticated)
):
    user = db.query(User).filter(
        User.id == current_user["id"]
    ).first()

    if not user:
        raise HTTPException(404, "User not found")

    if user.access_token :
        user.access_token = None
        user.token_type = None
        user.scope = None
        db.commit()

        message = "Google account disconnected successfully"
    else:
        message = "Google is already disconnected"

    # Dono case me cookie delete hogi
    clear_auth_cookies(response)

    return {"success": True, "message": message}