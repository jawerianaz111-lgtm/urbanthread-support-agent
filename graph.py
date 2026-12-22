from datetime import date
from typing import Literal, Optional, TypedDict

from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt
from pydantic import BaseModel

from tools import cancel_order, check_refund_eligibility, lookup_order

load_dotenv()

# Yahan wohi model likhein jo aap ke paas chal raha hai
MODEL_NAME = "openai/gpt-oss-120b"

# Demo ke liye date fixed hai, taake output har din ek jaisa aaye
TODAY = date(2026, 12, 15)


# ---------- AI ka hissa: message se zaroori cheezein nikalna ----------
class Extraction(BaseModel):
    intent: Literal["refund", "order_status", "cancel", "other"]
    order_id: Optional[str] = None
    email: Optional[str] = None


llm = ChatGroq(model=MODEL_NAME, temperature=0)
extractor = llm.with_structured_output(Extraction)

SYSTEM_PROMPT = (
    "You read the messages a customer sent to an online clothing store, in order. "
    "Use ALL the messages together. "
    "Return the intent: 'refund' if they want money back or want to return an item, "
    "'order_status' if they ask where their order is or its status, "
    "'cancel' if they want to cancel an order, otherwise 'other'. "
    "Return order_id as digits only (no # sign) and email exactly as written. "
    "If the order ID or email is not in the messages, return null. Never guess. "
    "If the customer corrects a detail later, use the latest value. "
    "The order ID and email may appear anywhere in a long message, even inside a story, "
    "so read the whole text carefully."
)


class State(TypedDict, total=False):
    message: str
    history: list
    intent: str
    order_id: str
    email: str
    order_result: dict
    decision: dict
    approved: bool
    reply: str


def understand_node(state: State) -> dict:
    history = state.get("history", []) + [state["message"]]
    conversation = "\n".join(history)
    try:
        result = extractor.invoke([("system", SYSTEM_PROMPT), ("human", conversation)])
    except Exception as e:
        print(f"[AI ERROR] {type(e).__name__}: {str(e)[:200]}")
        if type(e).__name__ == "RateLimitError":
            raise  # limit ka masla chhupana nahi, saaf dikhana hai
        # baaqi errors par safe raasta: koi action nahi, sirf dobara poochna
        return {"history": [], "intent": "other", "order_id": "", "email": ""}
    return {
        "history": history,
        "intent": result.intent,
        "order_id": (result.order_id or "").strip(),
        "email": (result.email or "").strip().lower(),
    }


# ---------- Code ka hissa: rules aur faislay ----------
def ask_info_node(state: State) -> dict:
    return {"reply": "Please share your order ID and the email used for the order, so I can help."}


def other_node(state: State) -> dict:
    return {"reply": "I can help with refunds, cancellations and order status. Could you tell me what you need?"}


def lookup_node(state: State) -> dict:
    return {"order_result": lookup_order(state["order_id"], state["email"])}


def not_found_node(state: State) -> dict:
    reason = state["order_result"]["reason"]
    return {"reply": f"Sorry, I couldn't find your order: {reason}. Please send your order ID and email again."}


def status_node(state: State) -> dict:
    order = state["order_result"]["order"]
    return {"reply": f"Your order for {order['item']} is {order['status']}."}


def cancel_node(state: State) -> dict:
    order = state["order_result"]["order"]
    result = cancel_order(order)
    if result["ok"]:
        return {"reply": f"Your order for {order['item']} has been cancelled."}
    return {"reply": f"Sorry, this order can't be cancelled: {result['reason']}."}


def eligibility_node(state: State) -> dict:
    order = state["order_result"]["order"]
    return {"decision": check_refund_eligibility(order, TODAY)}


def refund_node(state: State) -> dict:
    order = state["order_result"]["order"]
    return {"reply": f"Your refund of ${order['total']} for {order['item']} has been approved."}


def approval_node(state: State) -> dict:
    order = state["order_result"]["order"]
    answer = interrupt(f"Approve refund of ${order['total']} for {order['item']}?")
    return {"approved": answer == "yes"}


def rejected_node(state: State) -> dict:
    return {"reply": "Sorry, your refund request was reviewed and could not be approved."}


def denied_node(state: State) -> dict:
    return {"reply": f"Sorry, we can't refund this order: {state['decision']['reason']}"}


def escalate_node(state: State) -> dict:
    return {"reply": f"I've passed your request to a human agent. Reason: {state['decision']['reason']}"}


def reset_node(state: State) -> dict:
    # Kaam mukammal: agli baat naye sire se shuru hogi
    return {"history": []}


# ---------- Raste chunne wale functions ----------
def route_after_understand(state: State) -> str:
    if state["intent"] == "other":
        return "other"
    if not state["order_id"] or not state["email"]:
        return "ask_info"
    return "lookup"


def route_after_lookup(state: State) -> str:
    if not state["order_result"]["found"]:
        return "not_found"
    if state["intent"] == "refund":
        return "check_eligibility"
    if state["intent"] == "cancel":
        return "cancel"
    return "status"


def route_after_eligibility(state: State) -> str:
    return state["decision"]["decision"]


def route_after_approval(state: State) -> str:
    return "issue_refund" if state["approved"] else "rejected"


builder = StateGraph(State)
builder.add_node("understand", understand_node)
builder.add_node("ask_info", ask_info_node)
builder.add_node("other", other_node)
builder.add_node("lookup", lookup_node)
builder.add_node("not_found", not_found_node)
builder.add_node("status", status_node)
builder.add_node("cancel", cancel_node)
builder.add_node("check_eligibility", eligibility_node)
builder.add_node("issue_refund", refund_node)
builder.add_node("human_approval", approval_node)
builder.add_node("rejected", rejected_node)
builder.add_node("denied", denied_node)
builder.add_node("escalate", escalate_node)
builder.add_node("reset", reset_node)

builder.add_edge(START, "understand")
builder.add_conditional_edges("understand", route_after_understand)
builder.add_conditional_edges("lookup", route_after_lookup)
builder.add_conditional_edges(
    "check_eligibility",
    route_after_eligibility,
    {
        "auto_approve": "issue_refund",
        "needs_human_approval": "human_approval",
        "denied": "denied",
        "escalate": "escalate",
    },
)
builder.add_conditional_edges(
    "human_approval",
    route_after_approval,
    {"issue_refund": "issue_refund", "rejected": "rejected"},
)

# Poocha gaya ya baat adhoori hai: history rehti hai
builder.add_edge("ask_info", END)
builder.add_edge("other", END)
builder.add_edge("not_found", END)

# Kaam mukammal: history saaf karke khatam
for node in ["status", "cancel", "issue_refund", "rejected", "denied", "escalate"]:
    builder.add_edge(node, "reset")
builder.add_edge("reset", END)

graph = builder.compile(checkpointer=MemorySaver())