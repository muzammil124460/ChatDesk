from langgraph.graph import StateGraph,START,END
from ai.state.agent_state import Agent_state
from ai.agents.input import input_agent,system_prompt
from ai.agents.email import chat_controller
from langgraph.runtime import Runtime
import json
from pydantic_model.agent_contexts import Agent_context
from fastapi import HTTPException
from ai.agents.notion import notion_agent
from ai.agents.github import github_agent
from ai.agents.wikipedia import wikipedia_agent

from dotenv import load_dotenv
from ai.agents.drive import drive_agent
from ai.state.agent_state import Agent_state
from pydantic_model.agent_contexts import Agent_context
from ai.logic.state_handle_functions import is_failed , is_completed

import traceback
load_dotenv()
from ai.logic.state_handle_functions import old_result
from langgraph.checkpoint.memory import MemorySaver
from langgraph.errors import GraphInterrupt
from db.connection import get_db_context
from db.user import User
from ai.logic.context_manager import format_conversation_context
from contoler.notion_auth import get_notion_token
# Planner Input Node







def input_node(state):

    print("Input node activated")


    PLANNER_RULES = """
Create tasks ONLY for <latest_user_message>.
<conversation_history> is read-only reference. Those requests are already handled,
never create tasks from them.
Use history only to resolve words like "it", "that", "usko", "wahi".
Each task instruction must be self-contained, with all needed names, emails, dates and content.

# INSTRUCTUIONS
- never create tasks from them. <conversation_history>
- never return old response as a current response  <conversation_history>



"""

    context = format_conversation_context(state)


    try:
        
        
        ai_response = input_agent.invoke([

            {"role": "system", "content": system_prompt + PLANNER_RULES},
            {"role": "user", "content": f"""<conversation_history>
    {context}
    </conversation_history>

    <latest_user_message>
    {state.inputs}
    </latest_user_message>"""}

        ])


        return {
            "tasks": ai_response.tasks
        }

    except Exception as e:

        print("Input agent error:", repr(e))

        raise


def supervisor_node(state):

    print("supervisor node activated")

    for task in state.tasks:

        if task.status == "pending":

            return {
                "current_task": {
                    task.task_id: task.instruction
                }
            }

    return {
        "current_task": {}
    }

def supervised_node(state):

    print("supervisor routing activated")

    if not state.current_task:
        return "final_node"

    task_id = next(iter(state.current_task))

    task = next(
        task for task in state.tasks
        if task.task_id == task_id
    )

    if task.agent == "gmail":
        return "email_node"

    if task.agent == "notion":
        return "notion_node"

    if task.agent == "github":
        return "github_node"

    if task.agent == "wikipedia":
        return "wikipedia_node"

    if task.agent == "Google Drive":
        return "drive_node"

    if task.agent == "Google Calendar":
        return "calendar_node"

    if task.agent == "general":
        return "general_node"

    return "final_node"


async def email_node(state, runtime: Runtime[Agent_context]):

    print("email node activated")
    task_id = None



    try:
        task_id, instruction = next(iter(state.current_task.items()))


        past_result = old_result(state,task_id)


        
        response = await chat_controller(
                          runtime.context.credentials,
                            f"""


            This is your current instruction: {instruction}

            Previous dependent task results (if available):
            {past_result}

            Use these previous results if they are relevant.
            """
                      )

        updated_tasks = is_completed(state,response)

        return {
            "tasks": updated_tasks,
            "completed_task": [task_id],
            "current_task": {}
        }
    except GraphInterrupt:
        raise

    except Exception as e:

        print("Email error:", repr(e))
        updated_task = is_failed(state,e)

        return {
                        "tasks":updated_task ,
                        "current_task": {}  ,
                        "failed_task": [task_id]     
        }


async def notion_node(state,runtime:Runtime[Agent_context]):
     
      print("notion node activated")
      task_id = None
  


      try:
              user_id = state.user_id

              with get_db_context() as db:

                    user = db.query(User).filter(
                        User.id == int(user_id)
                    ).first()

                    if not user or not user.notion_access_token:
                      
                       updated_tasks = is_completed(
                                          state,
                                          "Please connect your notion account before performing notion tasks."
                                      )
                       task_id, instruction = next(iter(state.current_task.items()))
                       past_result = old_result(state,task_id)
                       
                      
                       return {
                                          "tasks": updated_tasks,
                                          "completed_task": [task_id],
                                          "current_task": {}
                                      }

              access_token = await get_notion_token(user, db)

              task_id, instruction = next(iter(state.current_task.items()))
              past_result = old_result(state,task_id)


      
              response = await notion_agent(
                          token= access_token,
                          query=  f"""
                                      This is your instruction: {instruction}
                          
                                      Previous dependent task results (if available):
                                      {past_result}
                          
                                      Use these previous results if they are relevant.
                                      """
                      )

              final_res =response["messages"][-1].content

              updated_tasks = is_completed(state,final_res)
              
              return {
                          "tasks": updated_tasks,
                          "completed_task": [task_id],
                          "current_task": {}
                      }

      except Exception as e:

        print("Notion error:", repr(e))

        updated_tasks = is_failed(state,e)
        return {
            "tasks": updated_tasks,
            "failed_task": [task_id],
            "current_task": {}
        }
      
          

async def github_node(state, runtime: Runtime[Agent_context]):

    print("github node activated")

    task_id = None


    try:

        task_id, instruction = next(iter(state.current_task.items()))

        user_id = state.user_id

        # Database se user aur GitHub token fetch karo
        with get_db_context() as db:

            user = db.query(User).filter(
                User.id == int(user_id)
            ).first()

            if not user or not user.github_access_token:

                updated_tasks = is_completed(
                    state,
                    "Please connect your GitHub account before performing GitHub tasks."
                )

                return {
                    "tasks": updated_tasks,
                    "completed_task": [task_id],
                    "current_task": {}
                }

            access_token = user.github_access_token


        # Database session ab close ho chuka hai.
        # Token local variable mein available hai.

        past_result = old_result(state, task_id)

        response = await github_agent(
            token=access_token,
            query=f"""
                This is your instruction: {instruction}

                Previous dependent task results:
                {past_result}

                Use these results if relevant.
            """
        )

        updated_tasks = is_completed(state, response)

        return {
            "tasks": updated_tasks,
            "completed_task": [task_id],
            "current_task": {}
        }

    except GraphInterrupt:
        raise

    except Exception as e:

        print("github node error:", repr(e))

        updated_tasks = is_failed(state, e)

        return {
            "tasks": updated_tasks,
            "failed_task": [task_id] if task_id else [],
            "current_task": {}
        }



async def wikipedia_node(state):

    print("Wikipedia node activated")
    task_id = None


    try:
        task_id, instruction = next(iter(state.current_task.items()))
        past_result = old_result(state,task_id)
        response = await wikipedia_agent(
            query=  f"""
                        This is your instruction: {instruction}
            
                        Previous dependent task results (if available):
                        {past_result}
            
                        Use these previous results if they are relevant.
                        """
        )

        updated_taskes = is_completed(state,response)
      

        return {
            "tasks": updated_taskes,
            "completed_task": [task_id],
            "current_task": {}
        }

    except Exception as e:

        print("Wikipedia node error:", repr(e))

        updated_tasks = is_failed(state,e)

        return {
                    "tasks": updated_tasks,
                    "failed_task": [task_id],
                    "current_task": {}
                }
        

from langgraph.runtime import Runtime
from fastapi import HTTPException



async def drive_node(state, runtime: Runtime[Agent_context]):

    print("Drive node activated")
    task_id = None

    try:
        task_id, instruction = next(iter(state.current_task.items()))
        past_result = old_result(state,task_id)
        response = await drive_agent(
            credentials=runtime.context.credentials,
            query=  f"""
                        This is your instruction: {instruction}
            
                        Previous dependent task results (if available):
                        {past_result}
            
                        Use these previous results if they are relevant.
                        """
        )


        updated_tasks = is_completed(state,response)

        return{
             "tasks":updated_tasks,
             "current_task":{},
             "completed_task":[task_id]

        }

       

    except Exception as e:
        print("Drive node error:", str(e))

        updated_tasks = is_failed(state,e)

        return {
                    "tasks": updated_tasks,
                    "failed_task": [task_id],
                    "current_task": {}
                }


from ai.agents.calendar import calendar_agent
from langgraph.runtime import Runtime
from pydantic_model.agent_contexts import Agent_context


async def calendar_node(state, runtime: Runtime[Agent_context]):

    print("Calendar node activated")
    task_id = None


    try:
        task_id, instruction = next(iter(state.current_task.items()))
        past_result = old_result(state,task_id)
       
        # 2. Calendar agent execute karo
        response = await calendar_agent(
            credentials=runtime.context.credentials,
            query=  f"""
                        This is your instruction: {instruction}
            
                        Previous dependent task results (if available):
                        {past_result}
            
                        Use these previous results if they are relevant.
                        """
        )

        updated_tasks = is_completed(state,response)
        return {
                    "tasks": updated_tasks,
                    "completed_task": [task_id],
                    "current_task": {}
                }

    

    
    except Exception as e:
        print("Calendar node error:", repr(e))

        updated_tasks = is_failed(state,e)

        return{
                     "tasks":updated_tasks,
                     "current_task":{},
                     "failed_task":[task_id]
        
                }


from ai.agents.general_agent import general_agent

async def general_node(state):

    task_id, instruction = next(iter(state.current_task.items()))
    past_result = old_result(state,task_id)



    

    try:
        response = await general_agent(
            instruction=f"""
            Task instruction: {instruction}

            Previous dependent task results:
            {past_result}
            """,
        )
        if not response:
             raise HTTPException(
                 status_code=401,
                 detail="response nod found"
             )

        updated_tasks = is_completed(state,res=response)

        return {
                             "tasks": updated_tasks,
                             "completed_task": [task_id],
                             "current_task": {}
                         }
    except Exception as e:
            print("general node error:", repr(e))
    
            updated_tasks = is_failed(state,e)
    
            return{
                         "tasks":updated_tasks,
                         "current_task":{},
                         "failed_task":[task_id]
            
                    }
         




from ai.agents.final import final_agent


async def final_node(state, runtime: Runtime[Agent_context]):

    print("final node activated")
    task_id = None

    try:

       
        # 2. Calendar agent execute karo
        response = await final_agent(state)

        print("final_node =>",response)

        

        return {
            "finale_result":response
        }
    

    
    except Exception as e:
        print("final node error:", repr(e))

        return{
            "error_result": str(e)
        }




builder = StateGraph(
    Agent_state,
    context_schema=Agent_context
    )



    # Assigning NODES HERE-----------------------------------------------------------


builder.add_node("input_node",input_node)
builder.add_node("email_node",email_node)
builder.add_node("notion_node",notion_node)
builder.add_node("github_node",github_node)
builder.add_node("wikipedia_node",wikipedia_node)
builder.add_node("drive_node",drive_node)
builder.add_node("calendar_node",calendar_node)
builder.add_node("final_node",final_node)
builder.add_node("supervisor_node", supervisor_node)
builder.add_node("general_node", general_node)



# Assigning EDGES HERE-------------------------------------------------------------


builder.add_edge(START, "input_node")
builder.add_edge("input_node", "supervisor_node")
builder.add_conditional_edges(
    "supervisor_node",
    supervised_node
)
# Every agent returns to Supervisor
builder.add_edge("email_node", "supervisor_node")
builder.add_edge("notion_node", "supervisor_node")
builder.add_edge("github_node", "supervisor_node")
builder.add_edge("wikipedia_node", "supervisor_node")
builder.add_edge("drive_node", "supervisor_node")
builder.add_edge("calendar_node", "supervisor_node")
builder.add_edge("general_node", "supervisor_node")


# Final node ends workflow
builder.add_edge("final_node", END)





