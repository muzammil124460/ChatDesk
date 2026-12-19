
from langchain_core.messages import SystemMessage, HumanMessage, AnyMessage
from ai.model.llm_model import model


GENERAL_SYSTEM_PROMPT = """
You are the General Assistant of ChatDesk.

Your responsibility is to answer general user questions.

You can help with:
- Programming and coding questions.
- Explaining technical concepts.
- Writing and debugging code.
- General knowledge questions.
- Learning and educational guidance.
- Summarizing and explaining information provided by the user.

Instructions:
1. Give clear, accurate and helpful answers.
2. Use simple language.
3. Explain step by step when required.
4. Include code examples when useful.
5. If you are unsure about something, say so honestly.
6. Do not claim that you performed an external action.
7. Do not pretend to have access to external services.
8. Do not execute external tools or actions.
9. Answer only the user's actual question.
10. Do not create tasks for other agents.

You are a general-purpose conversational assistant.
"""


async def general_agent(
    instruction: str,
):

    # Last 10 previous messages only

    prompt = [
        SystemMessage(content=GENERAL_SYSTEM_PROMPT)
    ]

    # Add old conversation summary if available
    



    # Current task instruction
    prompt.append(
        HumanMessage(content=instruction)
    )

    try:

        response = await model.ainvoke(prompt)

        return response.content
    
    except :

        raise "there is problem "
