
from fastapi import APIRouter, Depends

from contoler.threads import (
    create_thread_controller,
    get_threads_controller,
    get_thread_controller,
    delete_thread_controller
)
from depends.is_authenticated import is_authenticated

# Apne existing authentication dependency ka import path use karna


router = APIRouter(
    prefix="/threads",
    tags=["Threads"]
)


# Create new thread
@router.post("/")
def create_thread(
    current_user = Depends(is_authenticated)
):
    return create_thread_controller(
        user_id=current_user["id"]
    )


# Get all threads of logged-in user
@router.get("/")
def get_threads(
    current_user = Depends(is_authenticated)
):
    return get_threads_controller(
        user_id=current_user["id"]
    )


# Get particular thread
@router.get("/{thread_id}")
def get_thread(
    thread_id: int,
    current_user = Depends(is_authenticated)
):
    return get_thread_controller(
        thread_id=thread_id,
        user_id=current_user["id"]
    )


# Delete thread
@router.delete("/{thread_id}")
def delete_thread(
    thread_id: int,
    current_user = Depends(is_authenticated)
):
    return delete_thread_controller(
        thread_id=thread_id,
        user_id=current_user["id"]
    )
