from fastapi import HTTPException
from langgraph.types import Command

from pydantic_model.agent_contexts import Agent_context
from db.connection import get_db_context
from db.chat import Chat
from db.user import User

from db.thread import Thread
from ai.agents.titile_agent import generate_thread_title
from ai.logic.context_manager import prepare_conversation_context
import os
from contoler.auth import get_google_creds
from dotenv import load_dotenv


load_dotenv(override=True)

def get_state_value(state, key, default=None):
    if isinstance(state, dict):
        return state.get(key, default)
    return getattr(state, key, default)


def save_assistant_message(thread_id, message):
    with get_db_context() as db:
        db.add(Chat(thread_id=thread_id, role="assistant", message=message))
        db.commit()


async def chat_controller(request, query, credentials, user_data):



    graph = request.app.state.graph
    key = os.getenv("MODEL_API_KEY")

   
    print("query", query)

    if not query.thread_id:
        raise HTTPException(status_code=400, detail="Thread ID is required")

    if query.action not in ["message", "response"]:
        raise HTTPException(status_code=400, detail="Invalid action")

    context_data = await prepare_conversation_context(query.thread_id)

    config = {"configurable": {"thread_id": str(query.thread_id)}}


     # Google token check/refresh (graph chalne se pehle)
    with get_db_context() as db:
        user = db.query(User).filter(User.id == user_data["id"]).first()

        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        creds = get_google_creds(user, db)

    # 3. Prepare graph input
    context = Agent_context(creds)





    # 3. Prepare graph input

    if query.action == "message":

        print("yes it is message")
        graph_input = {
            "inputs": query.instruction,
            "conversation_summary": context_data["summary"],
            "recent_messages": context_data["messages"],
            "approval_required": False,
            "user_id": str(user_data["id"])
        }
        
        with get_db_context() as db:
        
                thread = db.query(Thread).filter(
                    Thread.id == query.thread_id,
                    Thread.user_id == user_data["id"]
                ).first()
        
                if not thread:
                    raise HTTPException(status_code=404, detail="Thread not found")

                
                title_needed = not thread.title or thread.title == "New Chat"

        
                if title_needed and query.action == "message":
                
                        title = await generate_thread_title(query.instruction)
                
                        with get_db_context() as db:
                
                            thread = db.query(Thread).filter(
                                Thread.id == query.thread_id,
                                Thread.user_id == user_data["id"]
                            ).first()
                
                            if thread:
                                thread.title = title
                                db.commit()
                
        
                db.add(Chat(
                    thread_id=query.thread_id,
                    role="user",
                    message=query.instruction or "REQUEST SEND"
                ))
                db.commit()
        
    else:
        graph_input = Command(
            resume={
                "status": query.status,
                "feedback": query.instruction
            }
        )

    # 4. Graph chalao aur seedha JSON return karo
    try:
        final_state = await graph.ainvoke(
            graph_input, config=config, context=context
        )


        response = final_state.get("finale_result")

        if final_state.get("__interrupt__"):
              interrupt = final_state["__interrupt__"][0].value

              response = {
                    "type": "approval_required",
                    "message": interrupt.get("message"),
                    "action": interrupt.get("opt"),
                    "body":interrupt.get("body")
                }
  
        elif final_state.get("error_result"):
                print("error cought in final state")
                response = {
                    "type": "error",
                    "message": final_state["error_result"]
                }

        else:
                response = {
                    "type": "response",
                    "message": response
                }

        print("response",response)

        with get_db_context() as db:
        
                thread = db.query(Thread).filter(
                    Thread.id == query.thread_id,
                    Thread.user_id == user_data["id"]
                ).first()
        
                if not thread:
                    raise HTTPException(status_code=404, detail="Thread not found")
        
        
                db.add(Chat(
                    thread_id=query.thread_id,
                    role="assistant",
                    message=response["message"]
                ))

                db.commit()


        return response
       

    except HTTPException:
        raise

    except Exception as e:
        print("Chat error:", repr(e))
        return {"type": "error", "message": str(e)}




from sqlalchemy import select

def get_profile(user_data):

    user_id = user_data["id"]

    try:
        with get_db_context() as db:

            query = select(User).where(User.id == user_id)

            result = db.execute(query)

            user = result.scalar_one_or_none()

            if not user:
                raise HTTPException(
                    status_code=404,
                    detail="User not found"
                )

            return {
                "id": user.id,
                "name": user.name,
                "email": user.email,
                "profile_picture": user.profile_picture
            }

    except HTTPException:
        raise

    except Exception as e:
        print("Profile error:", e)

        raise HTTPException(
            status_code=500,
            detail="Failed to fetch profile"
        )
