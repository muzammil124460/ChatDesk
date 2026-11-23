from pydantic import BaseModel , Field 


class interrupt_Class :
    status:str
    feedback:str = Field(default=None)