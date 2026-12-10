from fastapi import FastAPI
from db.connection import engine, Base
from starlette.middleware.sessions import SessionMiddleware
import os
from routes.auth import auth
from routes.chat import chat_route
from dotenv import load_dotenv
from routes.github_auth import github_route
from routes.notion_auth import notion_route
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
app.include_router(notion_route)



app.include_router(chat_route)
@app.get("/")
def test():
    return "server is started"