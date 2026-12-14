
from db.connection import get_db_context
from db.chat import Chat
from db.thread import Thread
from ai.logic.summary_manager import generate_summary


async def prepare_conversation_context(thread_id):

    # Database se messages aur summary read karo
    with get_db_context() as db:

        thread = db.query(Thread).filter(
            Thread.id == thread_id
        ).first()

        if not thread:
            raise ValueError("Thread not found")

        old_summary = thread.conversation_summary
        summary_through_id = thread.summary_through_id

        chats = db.query(Chat).filter(
            Chat.thread_id == thread_id
        ).order_by(Chat.id.asc()).all()

        # ORM objects ko plain dictionaries mein convert karo
        all_messages = [
            {
                "id": chat.id,
                "role": chat.role,
                "message": chat.message
            }
            for chat in chats
        ]

    # Last 10 messages recent history hain
    recent = all_messages[-10:]

    # Recent 10 se pehle wale messages summary ke candidates hain
    older_messages = all_messages[:-10] if len(all_messages) > 10 else []

    # Sirf previously unsummarized messages select karo
    pending = [
        item for item in older_messages
        if summary_through_id is None
        or item["id"] > summary_through_id
    ]

    # Har 5 ya zyada pending old messages par summary update
    if len(pending) >= 5:

        updated_summary = await generate_summary(
            old_summary,
            pending
        )

        with get_db_context() as db:

            thread = db.query(Thread).filter(
                Thread.id == thread_id
            ).first()

            if thread:
                thread.conversation_summary = updated_summary
                thread.summary_through_id = pending[-1]["id"]
                db.commit()

        old_summary = updated_summary
        pending = []

    # Agar 5 se kam old messages pending hain,
    # unhe bhi context mein rakho taaki information lose na ho.
    context_messages = pending + recent

    return {
        "summary": old_summary,
        "messages": [
            {
                "role": item["role"],
                "message": item["message"]
            }
            for item in context_messages
        ]
    }



def format_conversation_context(state):

    summary = state.conversation_summary or "No previous summary."

    recent_messages = state.recent_messages or []

    recent_text = "\n".join(
        f"{item['role']}: {item['message']}"
        for item in recent_messages
    )

    return f"""
PREVIOUS CONVERSATION SUMMARY:
{summary}

RECENT CONVERSATION:
{recent_text}
"""