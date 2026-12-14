
import json
from ai.model.llm_model import model
from langgraph.config import get_stream_writer


async def final_agent(state):

    data = json.dumps(state.tasks, indent=2, default=str)

    print("final agent answer:", data)

    prompt = f"""
You are the final response agent of ChatDesk,
an AI-powered student productivity assistant.

Your job is to prepare a clear and accurate final answer
for the user based on the task results.

USER REQUEST:
{state.inputs}

TASKS WITH THEIR EXECUTION DATA:
{data}

INSTRUCTIONS:
1. Understand the user's original request.
2. Summarize what each agent actually completed.
3. If the user requested a list, show the items in a numbered or
   bulleted list.
4. If multiple agents worked, combine their results in a logical order.
5. Clearly mention failed or incomplete tasks.
6. Never claim an operation succeeded unless its result confirms it.
7. Do not invent information that is missing from the results.
8. Use simple, friendly language.
9. Avoid repeating the same information.
10. Give the user one complete final answer.
11 .dont share not important detail 

Return only the final answer for the user.
"""

    # LangGraph custom stream writer
    writer = get_stream_writer()

    final_response = ""

    # Generate and receive tokens one by one
    async for chunk in model.astream(prompt):

        content = chunk.content

        if isinstance(content, str):
            token = content
        elif isinstance(content, list):
            token = "".join(
                block.get("text", "")
                for block in content
                if isinstance(block, dict)
            )
        else:
            token = ""

        if token:
            final_response += token

            # Send token to LangGraph stream
            writer(token)

    # Return complete response to final_node
    return final_response
