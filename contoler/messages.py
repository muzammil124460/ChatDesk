
from fastapi import HTTPException

from db.connection import get_db_context
from db.chat import Chat
from db.thread import Thread


def get_thread_messages(thread_id, user_data):

    try:
        with get_db_context() as db:

            # 1. Verify thread ownership
            thread = db.query(Thread).filter(
                Thread.id == thread_id,
                Thread.user_id == user_data["id"]
            ).first()


            if not thread:
                raise HTTPException(
                    status_code=404,
                    detail="Thread not found"
                )

            # 2. Fetch messages only from this thread
            messages = db.query(Chat).filter(
                Chat.thread_id == thread_id
            ).order_by(
                Chat.id.asc()
            ).all()

            print("messages=>",messages)
            


            # 3. Return messages
            return{ "messages":[
                {
                    "id": chat.id,
                    "thread_id": chat.thread_id,
                    "role": chat.role,
                    "message": chat.message
                }
                for chat in messages
            ]}

    except HTTPException:
        raise

    except Exception as e:
        print("Get messages error:", repr(e))

        raise HTTPException(
            status_code=500,
            detail="Failed to fetch messages"
        )
