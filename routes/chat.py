from fastapi   import Depends , APIRouter,Request
from db.connection import get_db
from depends.is_google_aut import get_gmail_credentials
from depends.is_authenticated import  is_authenticated
from  contoler.chat import chat_controller as chat
from pydantic_model.chat import Query
chat_route = APIRouter(
    prefix="/chat"
)


@chat_route.post("/chat")
async def chat_controller(request:Request,query:Query,credentials = Depends(get_gmail_credentials),user_data = Depends(is_authenticated)):
    return await chat(request,query,credentials,user_data) 