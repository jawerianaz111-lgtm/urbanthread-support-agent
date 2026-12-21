from typing import TypedDict
from langgraph.graph import StateGraph, START, END

class State(TypedDict):
    message: str
    reply: str

def respond(state: State) -> dict:
    return {"reply": f"You said: {state['message']}"}

builder = StateGraph(State)
builder.add_node("respond", respond)
builder.add_edge(START, "respond")
builder.add_edge("respond", END)
graph = builder.compile()

print(graph.invoke({"message": "Hello"})) 
