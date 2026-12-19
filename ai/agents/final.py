
import json
from ai.model.llm_model import model
from langchain.agents import create_agent


async def final_agent(state):

    data = json.dumps(state.tasks, indent=2, default=str)

    print("before final agent answer:", data)
    print("final agent activated")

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
3. If the user requested a list, show numbered or bulleted items.
4. If multiple agents worked, combine their results logically.
5. Clearly mention failed or incomplete tasks.
6. Never claim an operation succeeded unless confirmed.
7. Do not invent missing information.
8. Use simple, friendly language.
9. Avoid repeating information.
10. Give one complete final answer.
11. Do not share unimportant details.
12. Dont return the old question answer 

Return only the final answer for the user.
"""

    agent = create_agent(
        system_prompt=prompt,
        model=model
    )

    res = await agent.ainvoke({
    "messages": [
        {
            "role": "user",
            "content": "Prepare the final response."
        }
    ]
})

    final_answer = res["messages"][-1].content

    print("FINAL ANSWER TYPE:", type(final_answer))
    print("FINAL ANSWER:", final_answer)


    return final_answer
