from fastapi import APIRouter,Depends,HTTPException
from depends.is_authenticated import is_authenticated
from db.connection import get_db
from db.user import User

router = APIRouter(
    prefix="/integrations"
)


@router.get("/status")
def integrations_status(
    db: Session = Depends(get_db),
    current_user=Depends(is_authenticated),
):

    print("integration activated")
    user = db.query(User).filter(User.id == current_user["id"]).first()
    if not user:
        raise HTTPException(404, "User not found")

    return {
        "google": bool(user.access_token or user.refresh_token),
        "github": bool(user.github_access_token),
        "notion": bool(user.notion_access_token),
    }