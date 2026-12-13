
from fastapi import APIRouter, Depends

from contoler.messages import get_thread_messages
from depends.is_authenticated import  is_authenticated

router = APIRouter(
    prefix="/chats",
    tags=["Chats"]
)


@router.get("/{thread_id}")
def get_messages(
    thread_id: int,
    user_data=Depends(is_authenticated)
):
    return get_thread_messages(
        thread_id=thread_id,
        user_data=user_data
    )
