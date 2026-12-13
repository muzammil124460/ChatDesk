
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from db.connection import get_db
from db.user import User
from depends.is_authenticated import is_authenticated

router = APIRouter(prefix="/github", tags=["GitHub"])


@router.delete("/disconnect")
def disconnect_github(
    db: Session = Depends(get_db),
    current_user=Depends(is_authenticated)
):
    user = db.query(User).filter(
        User.id == current_user["id"]
    ).first()

    if not user:
        raise HTTPException(404, "User not found")

    if not user.github_access_token:
        return {
            "success": True,
            "message": "GitHub is already disconnected"
        }

    user.github_access_token = None
    user.github_scope = None

    db.commit()

    return {
        "success": True,
        "message": "GitHub disconnected successfully"
    }
