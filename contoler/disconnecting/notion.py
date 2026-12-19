
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from db.connection import get_db
from db.user import User
from depends.is_authenticated import is_authenticated

router = APIRouter(prefix="/notion", tags=["Notion"])


@router.delete("/disconnect")
def disconnect_notion(
    db: Session = Depends(get_db),
    current_user=Depends(is_authenticated)
):
    user = db.query(User).filter(
        User.id == current_user["id"]
    ).first()

    if not user:
        raise HTTPException(404, "User not found")

    if not user.notion_access_token:
        return {
            "success": True,
            "message": "Notion is already disconnected"
        }

    user.notion_access_token = None
    user.notion_workspace_id = None
    user.notion_workspace_name = None

    db.commit()

    return {
        "success": True,
        "message": "Notion disconnected successfully"
    }

