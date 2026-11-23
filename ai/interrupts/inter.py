from langgraph.types import interrupt
from pydantic_model.interrupt import interrupt_Class


def interrupts(operation,body,message):

    data = interrupt({
        "opt":operation,
        "message":message,
        "body":body
    })
    return data