
from ai.model.llm_model import model


async def generate_thread_title(message: str):

    prompt = f"""
    Generate a short title for this conversation.

    Rules:
    - Maximum 6 words.
    - Use simple English.
    - Do not add quotation marks.
    - Return only the title.

    User message: {message}
    """

    response = await model.ainvoke(prompt)

    return response.content.strip()
