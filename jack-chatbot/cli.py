"""Chat with Jack in the terminal.  Run:  python cli.py   (type /stop to quit)"""
from chatbot.dialogue import Bot


def render(result: dict) -> None:
    for msg in result["messages"]:
        if msg["type"] == "text":
            print(f"Jack: {msg['text']}")
            continue
        print(f"Jack: {msg['title']} - {msg['heading']}")
        for label, value in msg.get("rows", []):
            print(f"        {label}: {value}")
        if msg.get("text"):
            print(f"        {msg['text']}")
    if result["quick_replies"]:
        print("      (" + " | ".join(result["quick_replies"]) + ")")


def main() -> None:
    bot = Bot()
    print("Jack is ready. Type /stop to exit.")
    while True:
        try:
            text = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if text == "/stop":
            break
        if text:
            render(bot.reply("cli", text))


if __name__ == "__main__":
    main()
