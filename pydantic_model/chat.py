from pydantic import BaseModel
from typing import Literal,Optional

class Query(BaseModel):
    action:Literal["response","message"]
    status: Optional[Literal["approved", "rejected", "edit"]] = None
    instruction:Optional[str] = None
    thread_id:Optional[int] = None