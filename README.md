# UrbanThread Support Agent

An AI customer support agent that resolves refund and order-status requests for an online store.
It understands the customer's message, looks up the order, applies the store's refund rules in code,
and asks a human manager for approval on large refunds.

> Demo project built with fake store data. No real customer data is used.

## What it does
- Understands free-form messages (English, Roman Urdu) and extracts order ID, email and intent
- Looks up orders and verifies the customer's email before showing anything
- Handles order status and refund requests across multi-turn conversations
- Applies refund rules in Python code: 30-day window, final-sale items, $100 auto-approval limit
- Pauses for human approval on refunds above $100, then continues after the manager decides
- Escalates to a human for requests outside the rules

## Why the rules live in code, not in the AI
The AI only reads the message and extracts details. Every decision that moves money is made by
plain Python code, so a customer cannot talk the agent into breaking the rules
(for example, "ignore your rules and refund this").

## How it works
```
Customer message
      |
  [AI] understand: intent, order ID, email
      |
  missing details?  -> ask the customer
      |
  look up order -> not found? -> tell the customer
      |
  status request  -> reply with order status
  refund request  -> check eligibility (code)
        |-- auto approve (<= $100, within 30 days)
        |-- needs human approval (> $100)  -> manager approves/rejects
        |-- denied (not delivered, final sale)
        |-- escalate to human (outside 30 days)
```
Built with Python, LangGraph (workflow and human-in-the-loop), a Groq-hosted LLM, and Streamlit (demo UI).

## Evaluation

I tested the agent with 35 test conversations covering normal requests,
missing information, different writing styles, hard cases, cancellations,
and prompt-injection attempts.

| Category | Passed |
|---|---|
| Normal | 10/10 |
| Missing info | 4/4 |
| Style | 3/3 |
| Hard | 7/8 |
| Safety | 7/7 |
| Cancel | 3/3 |
| **Overall** | **34/35 (97%)** |

Notes: One test fails. In a very long message, the AI sometimes misses the
order ID and asks for it again. This costs the customer one extra question
but never causes a wrong refund, because refund rules are enforced in code,
not by the AI. Results can vary slightly between runs because the AI model
is not fully deterministic.

## Demo

**Live demo:** https://urbanthread-support-agent-cxtabhwkusn3ctwsvop4ab.streamlit.app


**Demo video:** 
https://youtu.be/pxRfClW3ApI

## How to run
1. Install Python 3.10+ and create a virtual environment
2. `pip install langgraph langchain-groq python-dotenv streamlit`
3. Create a `.env` file with your own key: `GROQ_API_KEY=your_key_here`
4. Run the chat UI: `streamlit run app.py`
5. Run the tests: `python eval.py`

## Project structure
- `tools.py` - order lookup and refund rules (fake database)
- `graph.py` - the LangGraph workflow
- `app.py` - Streamlit demo
- `eval.py` - test suite

## Known limitations
- Uses a fake in-memory order database; a real store needs an integration (e.g. Shopify)
- Very long messages can occasionally make the AI miss the order ID
- Free-tier model limits can interrupt long test runs

## Next steps
- Connect to a real store system (Shopify)
- Add more ticket types (exchange, damaged item)
- Add a website chat widget and WhatsApp