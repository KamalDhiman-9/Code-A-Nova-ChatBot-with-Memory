# ============================================================
#   Chatbot Memory Engine
#   Handles: User Profile, Conversation History,
#            Interests, Preferences, Context Persistence
#   Storage : JSON files + SQLite database
# ============================================================

import json
import sqlite3
import os
import re
from datetime import datetime
from pathlib import Path

# ── Storage Paths ─────────────────────────────────────────────
MEMORY_DIR   = "chatbot_memory"
DB_PATH      = os.path.join(MEMORY_DIR, "memory.db")
JSON_PATH    = os.path.join(MEMORY_DIR, "memory.json")
os.makedirs(MEMORY_DIR, exist_ok=True)


# ╔══════════════════════════════════════════════════════════════╗
# ║              SQLITE DATABASE LAYER                          ║
# ╚══════════════════════════════════════════════════════════════╝

def init_database():
    """Initialize SQLite database with all required tables."""
    conn = sqlite3.connect(DB_PATH)
    cur  = conn.cursor()

    # User profile table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS user_profile (
            key   TEXT PRIMARY KEY,
            value TEXT,
            updated_at TEXT
        )
    """)

    # Full conversation history
    cur.execute("""
        CREATE TABLE IF NOT EXISTS conversations (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT,
            role       TEXT,
            message    TEXT,
            timestamp  TEXT
        )
    """)

    # Extracted facts / memories about the user
    cur.execute("""
        CREATE TABLE IF NOT EXISTS memories (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            category   TEXT,
            fact       TEXT,
            confidence REAL DEFAULT 1.0,
            created_at TEXT,
            source     TEXT
        )
    """)

    # User interests and preferences
    cur.execute("""
        CREATE TABLE IF NOT EXISTS interests (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            topic      TEXT UNIQUE,
            strength   INTEGER DEFAULT 1,
            last_seen  TEXT
        )
    """)

    # Resources recommended per topic
    cur.execute("""
        CREATE TABLE IF NOT EXISTS resources (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            topic      TEXT,
            title      TEXT,
            url        TEXT,
            resource_type TEXT,
            recommended_at TEXT
        )
    """)

    conn.commit()
    conn.close()


# ── Profile Operations ────────────────────────────────────────

def set_profile(key, value):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        INSERT INTO user_profile (key, value, updated_at)
        VALUES (?, ?, ?)
        ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at
    """, (key, str(value), _now()))
    conn.commit()
    conn.close()

def get_profile(key, default=None):
    conn = sqlite3.connect(DB_PATH)
    row  = conn.execute("SELECT value FROM user_profile WHERE key=?", (key,)).fetchone()
    conn.close()
    return row[0] if row else default

def get_all_profile():
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute("SELECT key, value FROM user_profile").fetchall()
    conn.close()
    return {r[0]: r[1] for r in rows}


# ── Conversation History ──────────────────────────────────────

def save_message(session_id, role, message):
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "INSERT INTO conversations (session_id, role, message, timestamp) VALUES (?,?,?,?)",
        (session_id, role, message, _now())
    )
    conn.commit()
    conn.close()

def get_recent_history(session_id, limit=20):
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute("""
        SELECT role, message, timestamp FROM conversations
        WHERE session_id=?
        ORDER BY id DESC LIMIT ?
    """, (session_id, limit)).fetchall()
    conn.close()
    return list(reversed(rows))  # chronological order

def get_all_sessions():
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute("""
        SELECT DISTINCT session_id,
               MIN(timestamp) as started,
               COUNT(*) as msg_count
        FROM conversations
        GROUP BY session_id
        ORDER BY started DESC
    """).fetchall()
    conn.close()
    return rows

def get_total_messages():
    conn = sqlite3.connect(DB_PATH)
    count = conn.execute("SELECT COUNT(*) FROM conversations").fetchone()[0]
    conn.close()
    return count


# ── Memory / Facts ────────────────────────────────────────────

def save_memory(category, fact, source="auto", confidence=1.0):
    """Save an extracted fact about the user."""
    conn = sqlite3.connect(DB_PATH)
    # Avoid exact duplicates
    exists = conn.execute(
        "SELECT id FROM memories WHERE category=? AND fact=?", (category, fact)
    ).fetchone()
    if not exists:
        conn.execute(
            "INSERT INTO memories (category, fact, confidence, created_at, source) VALUES (?,?,?,?,?)",
            (category, fact, confidence, _now(), source)
        )
        conn.commit()
    conn.close()

def get_memories(category=None):
    conn = sqlite3.connect(DB_PATH)
    if category:
        rows = conn.execute(
            "SELECT category, fact, created_at FROM memories WHERE category=? ORDER BY id DESC",
            (category,)
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT category, fact, created_at FROM memories ORDER BY id DESC"
        ).fetchall()
    conn.close()
    return rows

def get_all_memories_grouped():
    mems  = get_memories()
    grouped = {}
    for cat, fact, ts in mems:
        grouped.setdefault(cat, []).append(fact)
    return grouped


# ── Interests ─────────────────────────────────────────────────

def update_interest(topic):
    """Increment interest strength for a topic."""
    topic = topic.lower().strip()
    conn  = sqlite3.connect(DB_PATH)
    exists = conn.execute("SELECT id, strength FROM interests WHERE topic=?", (topic,)).fetchone()
    if exists:
        conn.execute(
            "UPDATE interests SET strength=strength+1, last_seen=? WHERE topic=?",
            (_now(), topic)
        )
    else:
        conn.execute(
            "INSERT INTO interests (topic, strength, last_seen) VALUES (?,1,?)",
            (topic, _now())
        )
    conn.commit()
    conn.close()

def get_top_interests(n=10):
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute(
        "SELECT topic, strength FROM interests ORDER BY strength DESC LIMIT ?", (n,)
    ).fetchall()
    conn.close()
    return rows


# ── Resources ─────────────────────────────────────────────────

def save_resource(topic, title, url, resource_type="link"):
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "INSERT INTO resources (topic, title, url, resource_type, recommended_at) VALUES (?,?,?,?,?)",
        (topic, title, url, resource_type, _now())
    )
    conn.commit()
    conn.close()

def get_resources(topic):
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute(
        "SELECT title, url, resource_type FROM resources WHERE topic=? ORDER BY id DESC LIMIT 5",
        (topic.lower(),)
    ).fetchall()
    conn.close()
    return rows


# ╔══════════════════════════════════════════════════════════════╗
# ║              JSON BACKUP LAYER                              ║
# ╚══════════════════════════════════════════════════════════════╝

def export_memory_to_json():
    """Export full memory snapshot to JSON file (human-readable backup)."""
    data = {
        "exported_at"  : _now(),
        "user_profile" : get_all_profile(),
        "top_interests": [{"topic": t, "strength": s} for t, s in get_top_interests()],
        "memories"     : get_all_memories_grouped(),
        "total_messages": get_total_messages(),
    }
    with open(JSON_PATH, "w") as f:
        json.dump(data, f, indent=2)
    return data

def load_memory_from_json():
    """Load memory snapshot from JSON file."""
    if not os.path.exists(JSON_PATH):
        return {}
    with open(JSON_PATH) as f:
        return json.load(f)

def clear_all_memory():
    """Wipe all stored memory (fresh start)."""
    conn = sqlite3.connect(DB_PATH)
    for table in ["user_profile", "conversations", "memories", "interests", "resources"]:
        conn.execute(f"DELETE FROM {table}")
    conn.commit()
    conn.close()
    if os.path.exists(JSON_PATH):
        os.remove(JSON_PATH)


# ╔══════════════════════════════════════════════════════════════╗
# ║              CONTEXT EXTRACTOR                              ║
# ╚══════════════════════════════════════════════════════════════╝

# Patterns to extract key facts from user messages
EXTRACTION_RULES = [
    # Name
    (r"\bmy name is ([A-Z][a-z]+(?:\s[A-Z][a-z]+)?)", "name", "profile"),
    (r"\bcall me ([A-Z][a-z]+)",                        "name", "profile"),
    (r"\bi(?:'m| am) ([A-Z][a-z]+)",                   "name", "profile"),

    # Age
    (r"\bi(?:'m| am) (\d{1,2}) years old",             "age",  "profile"),
    (r"\bmy age is (\d{1,2})",                          "age",  "profile"),

    # Occupation
    (r"\bi(?:'m| am) (?:a |an )?(\w+ (?:developer|engineer|student|designer|analyst|scientist|teacher|manager|doctor|nurse|writer))", "occupation", "profile"),
    (r"\bi work as (?:a |an )?(.+?)(?:\.|,|$)",        "occupation", "profile"),
    (r"\bmy job is (.+?)(?:\.|,|$)",                   "occupation", "profile"),

    # Learning
    (r"\bi(?:'m| am) (?:learning|studying) (.+?)(?:\.|,|$)",    "learning",   "interest"),
    (r"\bi want to learn (.+?)(?:\.|,|$)",                       "learning",   "interest"),
    (r"\bi(?:'m| am) trying to learn (.+?)(?:\.|,|$)",           "learning",   "interest"),

    # Interests / hobbies
    (r"\bi (?:love|like|enjoy|prefer) (.+?)(?:\.|,|$)",          "interest",   "interest"),
    (r"\bmy (?:hobby|hobbies|passion|favorite) (?:is|are) (.+?)(?:\.|,|$)", "interest", "interest"),
    (r"\bi(?:'m| am) (?:interested|passionate) in (.+?)(?:\.|,|$)", "interest","interest"),

    # Location
    (r"\bi(?:'m| am) from ([A-Z][a-z]+(?:\s[A-Z][a-z]+)?)",     "location",   "profile"),
    (r"\bi live in ([A-Z][a-z]+(?:\s[A-Z][a-z]+)?)",             "location",   "profile"),

    # Goals
    (r"\bmy goal is (.+?)(?:\.|,|$)",                            "goal",       "profile"),
    (r"\bi want to (?:become|be) (?:a |an )?(.+?)(?:\.|,|$)",   "goal",       "profile"),

    # Experience
    (r"\bi have (\d+ years?) (?:of )?experience",                "experience", "profile"),
    (r"\bi(?:'ve| have) been (?:working|coding|programming) for (.+?)(?:\.|,|$)", "experience", "profile"),
]

# Topic keywords for interest detection
TOPIC_KEYWORDS = {
    "python"        : ["python", "django", "flask", "pandas", "numpy", "pytorch"],
    "javascript"    : ["javascript", "js", "react", "node", "vue", "typescript"],
    "machine learning": ["machine learning", "ml", "ai", "neural network", "deep learning"],
    "data science"  : ["data science", "data analysis", "statistics", "tableau", "power bi"],
    "web development": ["web", "html", "css", "frontend", "backend", "fullstack"],
    "databases"     : ["sql", "mysql", "postgresql", "mongodb", "database"],
    "devops"        : ["docker", "kubernetes", "aws", "cloud", "devops", "ci/cd"],
    "cybersecurity" : ["security", "hacking", "cybersecurity", "ethical hacking"],
    "mobile"        : ["android", "ios", "flutter", "react native", "mobile"],
    "gaming"        : ["game", "gaming", "unity", "unreal", "game development"],
    "music"         : ["music", "guitar", "piano", "singing", "song"],
    "fitness"       : ["gym", "fitness", "workout", "exercise", "running"],
    "reading"       : ["book", "reading", "novel", "literature"],
    "cooking"       : ["cooking", "recipe", "food", "baking"],
    "travel"        : ["travel", "country", "city", "trip", "vacation"],
}

def extract_facts_from_message(message):
    """
    Extract structured facts from a user message using regex patterns.
    Returns a list of (category, fact, memory_type) tuples.
    """
    facts = []
    msg_lower = message.lower()

    for pattern, category, mem_type in EXTRACTION_RULES:
        match = re.search(pattern, message, re.IGNORECASE)
        if match:
            fact = match.group(1).strip().rstrip(".,!?")
            facts.append((category, fact, mem_type))

    return facts

def detect_topics(message):
    """Detect which topics are mentioned in a message."""
    msg_lower = message.lower()
    found = []
    for topic, keywords in TOPIC_KEYWORDS.items():
        if any(kw in msg_lower for kw in keywords):
            found.append(topic)
    return found


# ╔══════════════════════════════════════════════════════════════╗
# ║              RESOURCE KNOWLEDGE BASE                        ║
# ╚══════════════════════════════════════════════════════════════╝

RESOURCES_DB = {
    "python": [
        ("Python Official Docs",          "https://docs.python.org/3/",                  "docs"),
        ("Automate the Boring Stuff",      "https://automatetheboringstuff.com/",         "book"),
        ("Real Python Tutorials",          "https://realpython.com/",                     "tutorial"),
        ("Python for Everybody (Coursera)","https://www.coursera.org/specializations/python", "course"),
    ],
    "machine learning": [
        ("fast.ai — Practical Deep Learning", "https://www.fast.ai/",                   "course"),
        ("Scikit-learn Documentation",         "https://scikit-learn.org/stable/",       "docs"),
        ("ML Crash Course — Google",           "https://developers.google.com/machine-learning/crash-course", "course"),
        ("Hands-On ML (Aurélien Géron)",       "https://www.oreilly.com/library/view/hands-on-machine-learning", "book"),
    ],
    "javascript": [
        ("MDN Web Docs",                   "https://developer.mozilla.org/",              "docs"),
        ("JavaScript.info",                "https://javascript.info/",                    "tutorial"),
        ("freeCodeCamp JS Course",         "https://www.freecodecamp.org/",               "course"),
        ("Eloquent JavaScript",            "https://eloquentjavascript.net/",             "book"),
    ],
    "data science": [
        ("Kaggle Learn",                   "https://www.kaggle.com/learn",                "course"),
        ("DataCamp",                       "https://www.datacamp.com/",                   "course"),
        ("Towards Data Science (Medium)",  "https://towardsdatascience.com/",             "blog"),
        ("Data Science Handbook",          "https://jakevdp.github.io/PythonDataScienceHandbook/", "book"),
    ],
    "web development": [
        ("The Odin Project",               "https://www.theodinproject.com/",             "course"),
        ("freeCodeCamp",                   "https://www.freecodecamp.org/",               "course"),
        ("CSS Tricks",                     "https://css-tricks.com/",                     "blog"),
        ("web.dev by Google",              "https://web.dev/",                            "docs"),
    ],
    "databases": [
        ("SQLZoo",                         "https://sqlzoo.net/",                         "tutorial"),
        ("PostgreSQL Docs",                "https://www.postgresql.org/docs/",            "docs"),
        ("MongoDB University",             "https://university.mongodb.com/",             "course"),
    ],
    "devops": [
        ("Docker Official Docs",           "https://docs.docker.com/",                    "docs"),
        ("Kubernetes Docs",                "https://kubernetes.io/docs/",                 "docs"),
        ("AWS Free Tier",                  "https://aws.amazon.com/free/",                "platform"),
    ],
    "cybersecurity": [
        ("TryHackMe",                      "https://tryhackme.com/",                      "platform"),
        ("Hack The Box",                   "https://www.hackthebox.com/",                 "platform"),
        ("OWASP Top 10",                   "https://owasp.org/www-project-top-ten/",      "docs"),
    ],
}

def get_resources_for_topic(topic):
    """Return curated resources for a given topic."""
    topic_lower = topic.lower()
    for key, resources in RESOURCES_DB.items():
        if key in topic_lower or topic_lower in key:
            return key, resources
    return None, []


# ── Utilities ─────────────────────────────────────────────────

def _now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

# Initialize DB on import
init_database()
