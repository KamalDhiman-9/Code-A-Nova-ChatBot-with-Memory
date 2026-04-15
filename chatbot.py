# ============================================================
#   Chatbot Brain — Context-Aware Response Engine
#   Uses stored memory to personalize every reply
# ============================================================

import random
import re
from datetime import datetime
from memory_engine import (
    get_profile, set_profile, get_all_profile,
    save_message, get_recent_history,
    save_memory, get_memories, get_all_memories_grouped,
    update_interest, get_top_interests,
    save_resource, get_resources,
    export_memory_to_json,
    extract_facts_from_message, detect_topics,
    get_resources_for_topic, clear_all_memory,
    get_total_messages,
)

SESSION_ID = datetime.now().strftime("session_%Y%m%d_%H%M%S")


# ╔══════════════════════════════════════════════════════════════╗
# ║              RESPONSE KNOWLEDGE BASE                        ║
# ╚══════════════════════════════════════════════════════════════╝

GREETINGS    = ["hi", "hello", "hey", "howdy", "hiya", "good morning", "good evening", "what's up"]
FAREWELLS    = ["bye", "goodbye", "see you", "later", "exit", "quit", "cya", "take care"]
THANKS       = ["thanks", "thank you", "cheers", "appreciate", "helpful"]
HOW_ARE_YOU  = ["how are you", "how r u", "how do you do", "you okay", "you good"]

GREETING_RESPONSES = [
    "Hey {name}! Great to see you again 😊 How can I help today?",
    "Hello {name}! I remember you. What's on your mind?",
    "Hi {name}! Ready to chat. What would you like to explore?",
]

FAREWELL_RESPONSES = [
    "Goodbye {name}! I'll remember everything we talked about. See you soon! 👋",
    "Take care {name}! Our conversation is saved — pick up right where we left off! 😊",
    "Bye {name}! Until next time. I've got your profile stored safely 🧠",
]

FIRST_GREETING = [
    "Hello! I'm MemBot 🤖 — a chatbot that remembers everything you tell me.\nWhat's your name?",
    "Hi there! I'm MemBot, your personal AI assistant with memory.\nFirst, what should I call you?",
]


# ╔══════════════════════════════════════════════════════════════╗
# ║              CONTEXT BUILDER                                ║
# ╚══════════════════════════════════════════════════════════════╝

def build_context_summary():
    """
    Build a rich context string from all stored memories.
    This is injected into every response to personalize it.
    """
    profile    = get_all_profile()
    interests  = get_top_interests(5)
    memories   = get_all_memories_grouped()
    total_msgs = get_total_messages()

    ctx = []

    name = profile.get("name")
    if name:
        ctx.append(f"User's name: {name}")

    age = profile.get("age")
    if age:
        ctx.append(f"Age: {age}")

    occupation = profile.get("occupation")
    if occupation:
        ctx.append(f"Occupation: {occupation}")

    location = profile.get("location")
    if location:
        ctx.append(f"Location: {location}")

    goal = profile.get("goal")
    if goal:
        ctx.append(f"Goal: {goal}")

    exp = profile.get("experience")
    if exp:
        ctx.append(f"Experience: {exp}")

    if interests:
        topics = ", ".join(t for t, _ in interests)
        ctx.append(f"Top interests: {topics}")

    for cat, facts in memories.items():
        if cat not in ("name", "age", "occupation", "location", "goal", "experience"):
            ctx.append(f"{cat.title()}: {'; '.join(facts[:3])}")

    ctx.append(f"Total messages exchanged: {total_msgs}")
    return "\n".join(ctx)


# ╔══════════════════════════════════════════════════════════════╗
# ║              RESPONSE GENERATOR                             ║
# ╚══════════════════════════════════════════════════════════════╝

def generate_response(user_message, session_id=SESSION_ID):
    """
    Generate a context-aware response to the user message.

    Steps:
      1. Save user message
      2. Extract and store facts
      3. Detect topics and update interests
      4. Choose and personalize response
      5. Save bot response
      6. Export memory snapshot

    Returns:
        str — bot response
    """
    msg_lower = user_message.lower().strip()
    name      = get_profile("name", "friend")

    # ── Save user message ──────────────────────────────────────
    save_message(session_id, "user", user_message)

    # ── Extract facts ──────────────────────────────────────────
    facts = extract_facts_from_message(user_message)
    for category, fact, mem_type in facts:
        save_memory(category, fact, source=session_id)
        if category == "name":
            set_profile("name", fact.title())
            name = fact.title()
        elif category in ("age", "occupation", "location", "goal", "experience"):
            set_profile(category, fact)

    # ── Detect and store topics ────────────────────────────────
    topics = detect_topics(user_message)
    for topic in topics:
        update_interest(topic)

    # ── Generate response ──────────────────────────────────────
    response = _route_message(msg_lower, user_message, name, topics, session_id)

    # ── Save bot response & export JSON ───────────────────────
    save_message(session_id, "assistant", response)
    export_memory_to_json()

    return response


def _route_message(msg_lower, original, name, topics, session_id):
    """Route message to the appropriate handler."""

    # ── Special commands ───────────────────────────────────────
    if msg_lower in ("/memory", "/profile", "/me"):
        return _cmd_show_memory(name)

    if msg_lower in ("/interests", "/topics"):
        return _cmd_show_interests(name)

    if msg_lower in ("/history", "/chat"):
        return _cmd_show_history(session_id, name)

    if msg_lower.startswith("/forget"):
        return _cmd_forget(name)

    if msg_lower in ("/help", "/commands"):
        return _cmd_help()

    if msg_lower.startswith("/resource") or msg_lower.startswith("/learn"):
        query = original.split(maxsplit=1)[1] if len(original.split()) > 1 else ""
        return _cmd_resources(query, name)

    # ── Greetings ──────────────────────────────────────────────
    if any(g in msg_lower for g in GREETINGS):
        if not get_profile("name"):
            return random.choice(FIRST_GREETING)
        resp = random.choice(GREETING_RESPONSES).format(name=name)
        # Add context-aware follow-up
        interests = get_top_interests(3)
        if interests:
            top = interests[0][0]
            resp += f"\n\nLast time you were interested in **{top}**. Want to continue with that?"
        return resp

    # ── Farewells ──────────────────────────────────────────────
    if any(f in msg_lower for f in FAREWELLS):
        return random.choice(FAREWELL_RESPONSES).format(name=name)

    # ── Thanks ─────────────────────────────────────────────────
    if any(t in msg_lower for t in THANKS):
        return f"You're welcome, {name}! 😊 That's what I'm here for. Anything else on your mind?"

    # ── How are you ────────────────────────────────────────────
    if any(h in msg_lower for h in HOW_ARE_YOU):
        return (
            f"I'm doing great, {name}! 🤖✨\n"
            f"I've been holding onto everything you've told me.\n"
            f"I remember you're interested in: "
            f"{', '.join(t for t,_ in get_top_interests(3)) or 'lots of things'}. "
            f"How about you?"
        )

    # ── Resource requests ──────────────────────────────────────
    resource_triggers = ["recommend", "suggest", "resource", "tutorial", "learn", "how to learn",
                         "where can i learn", "best way to learn", "course", "book"]
    if any(tr in msg_lower for tr in resource_triggers) and topics:
        return _suggest_resources(topics[0], name)

    # ── Name questions ─────────────────────────────────────────
    if "what" in msg_lower and ("my name" in msg_lower or "name am i" in msg_lower):
        stored = get_profile("name")
        if stored:
            return f"Your name is **{stored}** — I remembered! 😊"
        return "I don't know your name yet! What should I call you?"

    if "what do you know" in msg_lower or "what do you remember" in msg_lower:
        return _cmd_show_memory(name)

    # ── Context-aware responses ────────────────────────────────
    if facts or topics:
        return _contextual_response(name, facts, topics, original)

    # ── Recall past context ────────────────────────────────────
    context_resp = _check_past_context(msg_lower, name)
    if context_resp:
        return context_resp

    # ── Default response with memory touch ────────────────────
    return _default_response(name, topics)


def _contextual_response(name, facts, topics, original):
    """Build a response when new facts or topics are detected."""
    parts = []

    if facts:
        for category, fact, _ in facts[:2]:
            if category == "name":
                parts.append(f"Nice to meet you, **{fact.title()}**! I'll remember that. 😊")
            elif category == "learning":
                parts.append(
                    f"That's awesome that you're learning **{fact}**, {name}! "
                    f"I've noted that for you. 📚"
                )
                key, resources = get_resources_for_topic(fact)
                if resources:
                    parts.append(f"Would you like some resources for **{key}**? Just ask!")
            elif category == "interest":
                parts.append(
                    f"I've noted that you love **{fact}**, {name}! "
                    f"I'll keep that in mind for future suggestions. 🎯"
                )
            elif category == "goal":
                parts.append(
                    f"Great goal, {name} — **{fact}**! 🚀 "
                    f"I'll help you work towards it."
                )
            elif category == "occupation":
                parts.append(f"Got it! I'll remember you work as a **{fact}**, {name}.")
            else:
                parts.append(f"I've noted: **{category}** → {fact}. I'll remember that! 🧠")

    if topics and not facts:
        topic = topics[0]
        interests = get_top_interests(5)
        known_topics = [t for t, _ in interests]
        if topic in known_topics:
            parts.append(
                f"You've mentioned **{topic}** before, {name} — "
                f"it's clearly something you care about! 😊"
            )
        else:
            parts.append(
                f"Interesting! Sounds like you're exploring **{topic}**, {name}. "
                f"I've added it to your interests. 🧠"
            )
        key, resources = get_resources_for_topic(topic)
        if resources:
            parts.append(f"Want me to recommend some **{key}** resources?")

    if not parts:
        parts.append(_default_response(name, topics))

    return "\n\n".join(parts)


def _check_past_context(msg_lower, name):
    """Try to connect current message to past memories."""
    memories = get_all_memories_grouped()
    interests = get_top_interests(5)

    # Check if they're asking about something they mentioned before
    for cat, facts in memories.items():
        for fact in facts:
            if any(word in msg_lower for word in fact.lower().split() if len(word) > 3):
                return (
                    f"You mentioned **{fact}** earlier, {name}. "
                    f"Want to dive deeper into that? I can suggest resources or answer questions!"
                )

    # Proactive suggestion based on top interest
    if interests and random.random() < 0.3:
        top_topic = interests[0][0]
        return (
            f"By the way {name}, since you're into **{top_topic}**, "
            f"would you like me to recommend some great resources? Just say /resource {top_topic}!"
        )

    return None


def _suggest_resources(topic, name):
    """Build a resource suggestion response."""
    key, resources = get_resources_for_topic(topic)
    if not resources:
        return (
            f"I'd love to help you learn about **{topic}**, {name}! "
            f"I don't have specific resources for that yet, but try searching on "
            f"Coursera, freeCodeCamp, or YouTube for great tutorials. 📚"
        )

    lines = [f"Here are my top picks for learning **{key}**, {name}! 📚\n"]
    for title, url, rtype in resources:
        icon = {"docs": "📖", "book": "📗", "tutorial": "🎯",
                "course": "🎓", "blog": "✍️", "platform": "💻"}.get(rtype, "🔗")
        lines.append(f"{icon} **{title}**\n   {url}")
        save_resource(key, title, url, rtype)

    lines.append(f"\nHappy learning, {name}! 🚀 Let me know how it goes!")
    return "\n\n".join(lines)


def _default_response(name, topics):
    """Fallback response with light personalization."""
    interests = get_top_interests(3)
    topic_str = ", ".join(t for t, _ in interests) if interests else "various things"

    responses = [
        f"That's interesting, {name}! Tell me more — I'm all ears 👂",
        f"Got it, {name}. I'm storing that away in my memory! 🧠 What else is on your mind?",
        f"Interesting point, {name}! Based on your interest in {topic_str}, what would you like to explore?",
        f"I hear you, {name}! Feel free to share more — I remember everything. 😊",
        f"Thanks for sharing that, {name}! What would you like to talk about next?",
    ]
    return random.choice(responses)


# ╔══════════════════════════════════════════════════════════════╗
# ║              COMMAND HANDLERS                               ║
# ╚══════════════════════════════════════════════════════════════╝

def _cmd_show_memory(name):
    profile   = get_all_profile()
    interests = get_top_interests(8)
    memories  = get_all_memories_grouped()
    total     = get_total_messages()

    lines = [f"🧠 **Everything I Know About You, {name}**\n", "─" * 40]

    lines.append("\n👤 **Profile**")
    if profile:
        for k, v in profile.items():
            lines.append(f"   • {k.title():<15}: {v}")
    else:
        lines.append("   (No profile info yet — tell me about yourself!)")

    lines.append("\n🎯 **Top Interests**")
    if interests:
        for topic, strength in interests:
            bar = "▓" * min(strength, 10)
            lines.append(f"   • {topic:<20} {bar} ({strength}x mentioned)")
    else:
        lines.append("   (Tell me what you enjoy or are learning!)")

    lines.append("\n📝 **Stored Memories**")
    for cat, facts in memories.items():
        if cat not in profile:
            lines.append(f"   [{cat.upper()}]")
            for f in facts[:3]:
                lines.append(f"      • {f}")

    lines.append(f"\n💬 Total messages: {total}")
    lines.append("\nTip: Use /forget to reset, /interests for topic details, /help for all commands.")
    return "\n".join(lines)


def _cmd_show_interests(name):
    interests = get_top_interests(10)
    if not interests:
        return f"I haven't detected any strong interests yet, {name}! Tell me what you enjoy or are learning."

    lines = [f"🎯 **Your Interests, {name}**\n"]
    for i, (topic, strength) in enumerate(interests, 1):
        bar  = "▓" * min(strength, 15)
        key, resources = get_resources_for_topic(topic)
        res_note = f" — {len(resources)} resources available" if resources else ""
        lines.append(f"  {i}. {topic:<22} {bar} ({strength}x){res_note}")

    lines.append(f"\nUse `/resource <topic>` to get learning materials for any topic!")
    return "\n".join(lines)


def _cmd_show_history(session_id, name):
    history = get_recent_history(session_id, limit=10)
    if not history:
        return f"No conversation history yet for this session, {name}!"

    lines = [f"💬 **Recent Conversation ({name})**\n"]
    for role, message, ts in history:
        icon  = "👤" if role == "user" else "🤖"
        short = message[:100] + "..." if len(message) > 100 else message
        lines.append(f"{icon} [{ts[-8:-3]}] {short}")
    return "\n".join(lines)


def _cmd_resources(query, name):
    if not query:
        interests = get_top_interests(3)
        if interests:
            query = interests[0][0]
        else:
            return f"Tell me what topic you'd like resources for, {name}! E.g., `/resource python`"
    return _suggest_resources(query, name)


def _cmd_forget(name):
    clear_all_memory()
    return (
        "🗑️ Memory cleared! I've forgotten everything.\n"
        "We're starting fresh. What's your name?"
    )


def _cmd_help():
    return """🤖 **MemBot Commands**

💬 **Chat normally** — I'll remember everything you say!

📋 **Commands:**
  /memory      → See everything I know about you
  /interests   → View your tracked interests & strengths
  /history     → See recent conversation
  /resource    → Get learning resources (e.g., /resource python)
  /forget      → Clear all memory and start fresh
  /help        → Show this help message

🧠 **I automatically remember:**
  • Your name, age, location, occupation
  • What you're learning or interested in
  • Your goals and experience
  • Topics you mention repeatedly
  • Every message in our conversation

💡 **Try saying:**
  • "My name is Alex"
  • "I'm learning Python"
  • "I love machine learning"
  • "Recommend me some resources"
  • "What do you remember about me?"
"""
