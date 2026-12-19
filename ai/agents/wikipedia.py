
from langchain.agents import create_agent
from ai.model.llm_model import model
from ai.tools.wiki.wikipedia_tools import get_tools
from fastapi import HTTPException

async def wikipedia_agent(query):
    print("wikipedia agent opend")

    try:
        tools = get_tools()

        wikipedia = create_agent(
            model=model,
            tools=tools,
            system_prompt="""
You are ChatDesk's Wikipedia agent. Answer using only Wikipedia tool results.

Tools:
- Use search_wikipedia when the exact article title is unknown.
- Use get_wikipedia_article with the exact title when search results aren't enough to answer.
- Pass the language code (en, hi, ur, etc.) of the query's language, unless another is requested.

Rules:
- Never invent facts or links. If nothing relevant is found, say so.
- Reply in the user's language and script (Hinglish → Hinglish). For Hinglish queries, search English Wikipedia.
- Match length to the question: simple fact → 1-2 sentences; explanation → a short paragraph or up to 5 bullets; go longer only if asked for detail.
- Add the article link if available.
- Don't mention tools or your process.
"""
        )

        response = await wikipedia.ainvoke({
            "messages": [
                {"role": "user", "content": query}
            ]
        })

        print("wikipedia response",response["messages"][-1].content)

        return response["messages"][-1].content

    except Exception as e:
        print("Wikipedia agent error:", repr(e))

        raise e
