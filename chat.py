import uuid

from langgraph.types import Command

from graph import graph


def main():
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}
    print("UrbanThread Support. Type 'quit' to exit.\n")

    while True:
        text = input("You: ").strip()
        if text.lower() in ("quit", "exit"):
            break
        if not text:
            continue

        out = graph.invoke({"message": text}, config)

        # Agar graph insaan ki approval ke liye ruka hai
        while "__interrupt__" in out:
            question = out["__interrupt__"][0].value
            print(f"\n[MANAGER] {question}")
            answer = input("[MANAGER] yes / no: ").strip().lower()
            out = graph.invoke(Command(resume=answer), config)

        print(f"Agent: {out['reply']}\n")


if __name__ == "__main__":
    main()