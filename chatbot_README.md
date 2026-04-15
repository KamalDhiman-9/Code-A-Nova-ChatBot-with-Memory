# 🤖 MemBot — Chatbot with Memory & Context Persistence
### Advanced AI Chatbot that Remembers Everything Like Claude

---

## 📌 Project Overview

**MemBot** is a context-aware chatbot that remembers every interaction —
just like Claude does. Instead of treating each message independently,
it builds a persistent memory of the user across all sessions.

### What It Remembers
- 👤 **User profile** — name, age, occupation, location
- 🎯 **Interests & preferences** — topics you mention repeatedly
- 📚 **What you're learning** — automatically detected from conversation
- 🧠 **Key facts** — goals, experience, and personal details
- 💬 **Full conversation history** — every message, searchable
- 🔗 **Resources recommended** — what was suggested and when

---

## 📁 Project Structure

```
membot/
│
├── memory_engine.py     ← Core memory system (SQLite + JSON)
├── chatbot.py           ← Response engine & context builder
├── cli.py               ← Command-line interface
├── web_app.py           ← Flask web app with live memory panel
│
├── chatbot_memory/      ← Auto-created memory storage folder
│   ├── memory.db        ← SQLite database (all memory)
│   └── memory.json      ← Human-readable memory backup
│
└── README.md            ← This file
```

---

## ⚙️ Requirements & Installation

### Python Version
Python 3.8 or higher recommended.

### Install Dependencies
```bash
pip install flask
```

> All other libraries (`sqlite3`, `re`, `json`, `datetime`) are built into Python — no extra install needed!

---

## ▶️ How to Run

### Option 1 — Web App (Recommended)
```bash
python web_app.py
```
Open **http://127.0.0.1:5000** in your browser.

Features:
- 💬 Chat interface with typing indicator
- 🧠 Live memory panel (updates as you chat)
- 📊 Interest strength bars
- 👤 Profile display
- Quick command buttons

### Option 2 — Command Line
```bash
python cli.py
```
Simple terminal chat with welcome-back message and memory recall.

---

## 🧠 Memory Architecture

### Two-Layer Storage (SQLite + JSON)

```
┌─────────────────────────────────────────────┐
│              MEMORY ENGINE                  │
│                                             │
│  SQLite Database (memory.db)                │
│  ├── user_profile   → name, age, location   │
│  ├── conversations  → full chat history     │
│  ├── memories       → extracted facts       │
│  ├── interests      → topic strengths       │
│  └── resources      → recommended links     │
│                                             │
│  JSON Backup (memory.json)                  │
│  └── Human-readable snapshot (auto-synced)  │
└─────────────────────────────────────────────┘
```

### Why Both?
- **SQLite** → Fast querying, structured data, persistent across restarts
- **JSON** → Human-readable, portable, easy to inspect or export

---

## 🔍 How Context Extraction Works

MemBot uses regex patterns to automatically extract facts from natural language:

| What You Say | What Gets Stored |
|---|---|
| "My name is Alex" | profile → name: Alex |
| "I'm 25 years old" | profile → age: 25 |
| "I'm learning Python" | memory → learning: Python + interest updated |
| "I love machine learning" | memory → interest: machine learning |
| "I work as a data scientist" | profile → occupation: data scientist |
| "My goal is to become a developer" | profile → goal: become a developer |
| "I'm from London" | profile → location: London |
| "I have 3 years of experience" | profile → experience: 3 years |

---

## 💬 Commands

| Command | What It Does |
|---------|-------------|
| `/memory` | Show everything stored about you |
| `/interests` | View interest topics with strength bars |
| `/history` | See recent conversation messages |
| `/resource <topic>` | Get curated learning resources |
| `/forget` | Clear all memory and start fresh |
| `/help` | Show all available commands |

---

## 📚 Built-in Resource Library

MemBot includes curated resources for 8+ topics:

| Topic | Resources Available |
|-------|-------------------|
| Python | Official Docs, Real Python, Automate the Boring Stuff, Coursera |
| Machine Learning | fast.ai, Google ML Crash Course, Scikit-learn, O'Reilly Book |
| JavaScript | MDN, JavaScript.info, freeCodeCamp, Eloquent JS |
| Data Science | Kaggle Learn, DataCamp, Python Data Science Handbook |
| Web Development | The Odin Project, freeCodeCamp, CSS Tricks, web.dev |
| Databases | SQLZoo, PostgreSQL Docs, MongoDB University |
| DevOps | Docker Docs, Kubernetes Docs, AWS Free Tier |
| Cybersecurity | TryHackMe, Hack The Box, OWASP Top 10 |

---

## 💡 Example Conversation

```
You : Hi there!
Bot : Hello! I'm MemBot 🤖 — What's your name?

You : My name is Alex, I'm learning Python
Bot : Nice to meet you, Alex! I've noted you're learning Python.
      Would you like some resources for Python? Just ask!

You : Yes please!
Bot : Here are my top picks for learning Python, Alex! 📚
      📖 Python Official Docs → https://docs.python.org/3/
      📗 Automate the Boring Stuff → https://automatetheboringstuff.com/
      🎯 Real Python Tutorials → https://realpython.com/
      🎓 Python for Everybody → https://coursera.org/...

--- (Next session, days later) ---

You : Hey!
Bot : Welcome back, Alex! 👋
      I remember 14 messages from our past conversations.
      Your top interests: python, machine learning
      Last time you were interested in python. Want to continue?
```

---

## 🚀 Ideas to Extend This Project

1. **OpenAI / Gemini Integration** — Replace rule-based responses with a real LLM API
2. **Voice Input** — Add speech-to-text with the `SpeechRecognition` library
3. **Multi-user Support** — Add login system so multiple users have separate memories
4. **Emotion Detection** — Detect mood from messages and adapt tone
5. **Scheduled Reminders** — "Remind me to review Python tomorrow"
6. **Export Memory** — Download your full memory as a PDF report

---

## 🐛 Common Issues & Fixes

| Problem | Cause | Fix |
|---------|-------|-----|
| `ModuleNotFoundError: flask` | Flask not installed | `pip install flask` |
| Port 5000 in use | Another app running | Change to `app.run(port=5001)` |
| Memory not persisting | DB file deleted | Don't delete `chatbot_memory/` folder |
| Bot not recognizing name | Different phrasing | Try "My name is Alex" exactly |

---

## 📖 Key Concepts

| Concept | Explanation |
|---------|-------------|
| **Context Persistence** | Storing conversation state between sessions |
| **SQLite** | Lightweight, file-based relational database built into Python |
| **Regex Extraction** | Pattern matching to pull structured facts from free text |
| **Cosine Similarity** | Measuring topic relevance (used in advanced versions) |
| **Session ID** | Unique identifier for each conversation session |
| **Intent Detection** | Identifying what the user wants from their message |

---

*Built with ❤️ using Python, SQLite, NLTK, and Flask*
