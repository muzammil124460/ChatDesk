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
load_dotenv()

app = FastAPI()


# connection of db
Base.metadata.create_all(bind=engine)
print("Database tables created successfully!")



# middleware
app.add_middleware(
    SessionMiddleware,
    secret_key=os.getenv("MIDD_SECRETE"),
     same_site="lax",
    https_only=False,  


)


app.include_router(auth)
app.include_router(github_route)
app.include_router(router)
app.include_router(message_router)
app.include_router(notion_route)
app.include_router(disconnect_router)
app.include_router(chat_route)



@app.get("/")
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
        print("health error", e)

        return {"error": str(e)}

    