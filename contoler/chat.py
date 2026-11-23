
from ai_main import graph
from fastapi import HTTPException
from pydantic_model.agent_contexts import Agent_context
from langgraph.types import Command


async def chat_controller(query,credentials,user_data):



    print("chat controller activated")
    print("user_id => ",user_data["id"])
    print("query",query.instruction,"type",query.status)
    config = {
            "configurable": {
                "thread_id": "1"
            }
        }

    

    try:


        context = Agent_context(credentials)

        if query.action == "message":
        
            response = await graph.ainvoke({
                "inputs": query.instruction,
                "approval_required": False,
                "user_id":str(user_data["id"])
            
            }  ,
        config=config,

        context=context
)   

        elif query.action == "response":

            response = await graph.ainvoke(
          
            Command(
                resume={
                    "status":query.status,
                    "feedback":query.instruction
                      }
                   ),
                   config=config,
             context=context,


            )


        if response.get("__interrupt__"):

            interrupt_data = response["__interrupt__"][0].value

            return {
                "status": "interrupted",
                "interrupt": interrupt_data["message"]
            }




        return response["finale_result"]
    except Exception as e:

        print("AI error:", repr(e))

        raise HTTPException(
            status_code=500,
            detail=f"AI execution failed {str(e)}"
        )
    

