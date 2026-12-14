
import json

from fastapi import HTTPException,Request
from fastapi.responses import StreamingResponse

from langgraph.types import Command

from pydantic_model.agent_contexts import Agent_context

from db.connection import get_db_context
from db.chat import Chat
from db.thread import Thread
from langchain_core.messages import HumanMessage
from ai.agents.titile_agent import generate_thread_title
from ai.logic.context_manager import prepare_conversation_context

def get_state_value(state, key, default=None):

    if isinstance(state, dict):
        return state.get(key, default)

    return getattr(state, key, default)


async def chat_controller(request ,query, credentials, user_data):


    graph = request.app.state.graph

    print("chat controller activate")

    
    print(query)


    if not query.thread_id:
        raise HTTPException(
            status_code=400,
            detail="Thread ID is required"
        )

    context_data = await prepare_conversation_context(
    query.thread_id
)

    if query.action not in ["message", "response"]:
        raise HTTPException(
            status_code=400,
            detail="Invalid action"
        )

    config = {
        "configurable": {
            "thread_id": str(query.thread_id)
        }
    }

    # 1. Verify thread and save user message
    with get_db_context() as db:

        thread = db.query(Thread).filter(
            Thread.id == query.thread_id,
            Thread.user_id == user_data["id"]
        ).first()

        if not thread:
            raise HTTPException(
                status_code=404,
                detail="Thread not found"
            )

        title_needed = (
            not thread.title or thread.title == "New Chat"
        )

        user_chat = Chat(
            thread_id=query.thread_id,
            role="user",
            message=query.instruction
        )

        db.add(user_chat)
        db.commit()

    # 2. Generate thread title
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

    # 3. Prepare graph input
    context = Agent_context(credentials)

    if query.action == "message":

        graph_input = {
            "inputs": query.instruction,
            
        "conversation_summary": context_data["summary"],
        "recent_messages": context_data["messages"],

        
        
            "approval_required": False,
            "user_id": str(user_data["id"])
        }

    else:

        graph_input = Command(
            resume={
                "status": query.status,
                "feedback": query.instruction
            }
        )

    # 4. Streaming generator
    async def generate():

        final_state = None

        try:

            async for mode, chunk in graph.astream(
                graph_input,
                config=config,
                context=context,
                stream_mode=["custom", "values"]
            ):

                # Keep latest graph state
                if mode == "values":
                    final_state = chunk

                # 5. Send only final-agent tokens
                elif mode == "custom":

                    token = (
                        chunk if isinstance(chunk, str)
                        else str(chunk)
                    )

                    yield (
                        "data: "
                        + json.dumps({
                            "type": "token",
                            "content": token
                        })
                        + "\n\n"
                    )

            # 6. Check interrupt AFTER graph execution
            interrupt_data = get_state_value(
                final_state,
                "__interrupt__"
            )

            if interrupt_data:

                interrupt_value = interrupt_data[0].value
                interrupt_message = interrupt_value["message"]

                # Save complete interrupt message once
                with get_db_context() as db:

                    assistant_chat = Chat(
                        thread_id=query.thread_id,
                        role="assistant",
                        message=interrupt_message
                    )

                    db.add(assistant_chat)
                    db.commit()

                # Send complete message, not token chunks
                yield (
                    "data: "
                    + json.dumps({
                        "type": "interrupted",
                        "content": interrupt_message
                    })
                    + "\n\n"
                )

                return

            # 7. Get final answer
            final_result = get_state_value(
                final_state,
                "finale_result"
            )

            if final_result is None:
                raise ValueError(
                    "Final response was not generated"
                )

            # 8. Save final answer once
            with get_db_context() as db:

                assistant_chat = Chat(
                    thread_id=query.thread_id,
                    role="assistant",
                    message=str(final_result)
                )

                db.add(assistant_chat)
                db.commit()

            # 9. Send completion event
            yield (
                "data: "
                + json.dumps({
                    "type": "done",
                    "content": str(final_result)
                })
                + "\n\n"
            )

        except Exception as e:

            print("Streaming error:", repr(e))

            yield (
                "data: "
                + json.dumps({
                    "type": "error",
                    "content": str(e)
                })
                + "\n\n"
            )

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )
