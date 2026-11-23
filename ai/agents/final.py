
import json
from ai.model.llm_model import model


async def final_agent(state):

    data = json.dumps(state.tasks, indent=2, default=str)

    print("final agent answer: ",data)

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

Return only the final answer for the user.
"""

    response = await model.ainvoke(prompt)

    return response.content
