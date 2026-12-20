from fastapi import FastAPI
from db.connection import engine, Base
from starlette.middleware.sessions import SessionMiddleware
import os
from routes.auth import auth
from routes.chat import chat_route
from dotenv import load_dotenv
from routes.github_auth import github_route
from routes.notion_auth import notion_route
from routes.thread import router
from db.thread import Thread
from db.chat import Chat
from db.user import User
from routes.message import router as message_router
from routes.disconnect import router as disconnect_router
from db.connection import get_db_context
from ai_main import builder
from fastapi.middleware.cors import CORSMiddleware
from routes.integration import router as int_router


load_dotenv()



# connection of db
Base.metadata.create_all(bind=engine)
print("Database tables created successfully!")


from contextlib import asynccontextmanager
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
import os

@asynccontextmanager
async def lifespan(app:FastAPI):

    async with AsyncPostgresSaver.from_conn_string(
        os.getenv("DIRECT_URL")
    ) as checkpointer:

        await checkpointer.setup()

        app.state.graph = builder.compile(
            checkpointer=checkpointer
        )

        yield


app = FastAPI(lifespan=lifespan)


# middleware
is_prod = os.getenv("ENV") == "production"

app.add_middleware(
    SessionMiddleware,
    secret_key=os.getenv("MIDD_SECRETE"),
    same_site="none" if is_prod else "lax",
    https_only=is_prod,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://whitefox8446.website",
        "https://www.whitefox8446.website",
        "https://chatdesk-client.onrender.com",   # purana frontend URL, chahiye to rakho
        "http://localhost:5173",  
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(auth)
app.include_router(github_route)
app.include_router(router)
app.include_router(message_router)
app.include_router(notion_route)
app.include_router(disconnect_router)
app.include_router(chat_route)
app.include_router(int_router)


@app.api_route("/health",methods=["GET", "HEAD"])
def test():

    try:

        with get_db_context() as db:

            response = db.query(User).first()

            if not response:
                return {"message": "No user found"}

            return {
                "name": response.name
            }

    except Exception as e:

        return {"error": str(e)}

    