#!/usr/bin/env python3
# ============================================================
#   MemBot — CLI Interface
#   Run: python cli.py
# ============================================================

from chatbot import generate_response, SESSION_ID
from memory_engine import get_profile, get_total_messages, get_top_interests

BANNER = """
╔══════════════════════════════════════════════════════╗
║         🤖  MemBot — Chatbot with Memory            ║
║   I remember everything you tell me, forever! 🧠   ║
╚══════════════════════════════════════════════════════╝
Type /help for commands  |  Type 'quit' or 'bye' to exit
"""

def run_cli():
    print(BANNER)

    # Personalized welcome back
    name        = get_profile("name")
    total_msgs  = get_total_messages()
    interests   = get_top_interests(3)

    if name and total_msgs > 0:
        print(f"👋 Welcome back, {name}!")
        print(f"   I remember {total_msgs} messages from our past conversations.")
        if interests:
            topics = ", ".join(t for t, _ in interests)
            print(f"   Your top interests: {topics}")
        print()
    else:
        print("👋 First time here? Let me introduce myself!\n")

    print("-" * 54)

    while True:
        try:
            user_input = input("\n You: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\n\n👋 Goodbye! See you next time!")
            break

        if not user_input:
            continue

        if user_input.lower() in ("quit", "exit", "q"):
            name = get_profile("name", "friend")
            print(f"\n 🤖 MemBot: Goodbye, {name}! I'll remember everything. 👋\n")
            break

        response = generate_response(user_input, SESSION_ID)

        print(f"\n 🤖 MemBot: {response}\n")
        print("-" * 54)


if __name__ == "__main__":
    run_cli()
