from langgraph.graph import StateGraph
from pydantic import BaseModel,Field
from typing import Any

class Tasks(BaseModel):
    task_id:str
    agent:str
    instruction:str
    status:str
    result:str | None= None
    error:str| None = None
    depends_on:list[str]

class Agent_state(BaseModel):

    inputs : str

    user_id:str

    tasks : list[Tasks] = Field(default_factory=list)

    current_task : dict[str , Any]=Field(default_factory=dict)

    completed_task : list[str] | None = None

    failed_task :list[str] | None = None


    # human approval

    approval_required:bool = False
    approval_status : str | None=None

    finale_result : str | None = None
    error_result : str | None = None


class PlannerOutput(BaseModel):
    tasks: list[Tasks]
