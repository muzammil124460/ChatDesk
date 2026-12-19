
from fastapi import HTTPException

from db.connection import get_db_context
from db.thread import Thread


# Create a new thread
def create_thread_controller(user_id: int, title: str = "New Chat"):

    try:
        with get_db_context() as db:

            thread = Thread(
                user_id=user_id,
                title=title
            )

            db.add(thread)
            db.commit()
            db.refresh(thread)

            return {
                "success": True,
                "message": "Thread created successfully",
                "thread_id": thread.id,
                "title": thread.title
            }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )


# Get all threads of a user
def get_threads_controller(user_id: int):
    print("user id => ",user_id)

    try:
        with get_db_context() as db:

            threads = (
                db.query(Thread)
                .filter(Thread.user_id == user_id)
                .order_by(Thread.id.desc())
                .all()
            )

            print("threads data=>",threads)

            return [
                {
                    "id": thread.id,
                    "title": thread.title,
                }
                for thread in threads
            ]

    except Exception as e:
        import traceback
        traceback.print_exc()   # poora error Logs mein dikhega
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )


# Get one particular thread
def get_thread_controller(thread_id: int, user_id: int):

    try:
        with get_db_context() as db:

            thread = (
                db.query(Thread)
                .filter(
                    Thread.id == thread_id,
                    Thread.user_id == user_id
                )
                .first()
            )

            if not thread:
                raise HTTPException(
                    status_code=404,
                    detail="Thread not found"
                )

            return {
                "id": thread.id,
                "title": thread.title,
                "created_at": thread.created_at
            }

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )


# Delete a thread
def delete_thread_controller(thread_id: int, user_id: int):
    print("delete_thread_controller",thread_id,"user id",user_id)

    try:
        with get_db_context() as db:

            thread = (
                db.query(Thread)
                .filter(
                    Thread.id == thread_id,
                    Thread.user_id == user_id
                )
                .first()
            )

            print("thread_ID",thread.id,thread.user_id)

            if not thread:
                raise HTTPException(
                    status_code=404,
                    detail="Thread not found"
                )

            db.delete(thread)
            db.commit()

            print("deleted")



            return {
                "success": True,
                "message": "Thread deleted successfully"
            }

    except HTTPException:
        raise

    except Exception as e:
        print(e)
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )
