
from langchain_core.messages import SystemMessage, HumanMessage
from ai.model.llm_model import model


SUMMARY_PROMPT = """
You maintain a concise long-term summary of a conversation.

Combine the previous summary and new messages.

Preserve:
- User's name and important preferences
- Ongoing projects and their technical details
- Important decisions and requirements
- Unresolved tasks and useful context

Remove:
- Repeated information
- Unimportant greetings
- Unnecessary details

Never invent facts.
Return only the updated summary.
"""


async def generate_summary(old_summary, old_messages):

    conversation = "\n".join(
        f"{item['role']}: {item['message']}"
        for item in old_messages
    )

    response = await model.ainvoke([
        SystemMessage(content=SUMMARY_PROMPT),
        HumanMessage(content=f"""
Previous summary:
{old_summary or "No previous summary"}

New conversation messages:
{conversation}

Create the updated summary.
""")
    ])

    return response.content
