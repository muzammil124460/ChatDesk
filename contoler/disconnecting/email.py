
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from db.connection import get_db
from db.user import User
from depends.is_authenticated import is_authenticated

router = APIRouter(prefix="/google", tags=["Google"])


@router.delete("/disconnect")
def disconnect_google(
    db: Session = Depends(get_db),
    current_user=Depends(is_authenticated)
):
    user = db.query(User).filter(
        User.id == current_user["id"]
    ).first()

    if not user:
        raise HTTPException(404, "User not found")

    if not user.access_token and not user.refresh_token:
        return {
            "success": True,
            "message": "Google is already disconnected"
        }

    user.access_token = None
    user.refresh_token = None
    user.expires_at = None
    user.token_type = None
    user.scope = None

    db.commit()

    return {
        "success": True,
        "message": "Google account disconnected successfully"
    }
