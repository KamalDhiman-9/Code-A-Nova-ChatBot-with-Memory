"""
MemBot Web App — Flask
Run: python web_app.py
Open: http://127.0.0.1:5000
"""

from flask import Flask, request, jsonify, render_template_string
from chatbot import generate_response, SESSION_ID
from memory_engine import (
    get_profile, get_all_profile, get_top_interests,
    get_all_memories_grouped, get_total_messages,
    get_recent_history, export_memory_to_json
)

app = Flask(__name__)

HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>MemBot — Chatbot with Memory</title>
  <style>
    *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

    body {
      font-family: 'Segoe UI', sans-serif;
      background: #0d1117;
      color: #e6edf3;
      display: flex;
      height: 100vh;
      overflow: hidden;
    }

    /* ── Sidebar ── */
    .sidebar {
      width: 300px; min-width: 260px;
      background: #161b22;
      border-right: 1px solid #30363d;
      display: flex; flex-direction: column;
      overflow: hidden;
    }

    .sidebar-header {
      padding: 20px 16px 12px;
      border-bottom: 1px solid #30363d;
    }
    .sidebar-header h2 { font-size: 1rem; color: #58a6ff; margin-bottom: 4px; }
    .sidebar-header p  { font-size: 0.78rem; color: #8b949e; }

    .sidebar-section { padding: 14px 16px; border-bottom: 1px solid #21262d; }
    .sidebar-section h3 { font-size: 0.75rem; text-transform: uppercase;
      letter-spacing: 0.08em; color: #8b949e; margin-bottom: 10px; }

    .profile-item { display: flex; justify-content: space-between;
      font-size: 0.82rem; margin-bottom: 6px; }
    .profile-key   { color: #8b949e; }
    .profile-value { color: #e6edf3; font-weight: 500; text-align: right;
      max-width: 160px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

    .interest-item { margin-bottom: 8px; }
    .interest-top  { display: flex; justify-content: space-between;
      font-size: 0.8rem; margin-bottom: 3px; }
    .interest-name { color: #e6edf3; }
    .interest-count { color: #8b949e; font-size: 0.75rem; }
    .interest-bar-bg { background: #21262d; border-radius: 4px; height: 5px; }
    .interest-bar    { background: linear-gradient(90deg,#238636,#2ea043);
      border-radius: 4px; height: 5px; transition: width 0.5s; }

    .memory-chip {
      display: inline-block; padding: 3px 10px; border-radius: 12px; font-size: 0.75rem;
      background: #21262d; border: 1px solid #30363d; margin: 2px;
      color: #c9d1d9;
    }

    .stats-row { display: flex; gap: 8px; margin-top: 4px; }
    .stat-box {
      flex: 1; background: #21262d; border-radius: 8px; padding: 10px;
      text-align: center; border: 1px solid #30363d;
    }
    .stat-val { font-size: 1.4rem; font-weight: 700; color: #58a6ff; }
    .stat-lbl { font-size: 0.7rem; color: #8b949e; margin-top: 2px; }

    .cmd-chip {
      display: inline-block; padding: 3px 9px; border-radius: 6px; font-size: 0.75rem;
      background: #1f2937; border: 1px solid #374151; color: #93c5fd;
      cursor: pointer; margin: 2px; font-family: monospace;
      transition: background 0.15s;
    }
    .cmd-chip:hover { background: #374151; }

    /* ── Chat Area ── */
    .chat-area {
      flex: 1; display: flex; flex-direction: column; overflow: hidden;
    }

    .chat-header {
      padding: 16px 24px;
      border-bottom: 1px solid #30363d;
      display: flex; align-items: center; gap: 12px;
    }
    .bot-avatar {
      width: 38px; height: 38px; border-radius: 50%;
      background: linear-gradient(135deg,#1f6feb,#388bfd);
      display: flex; align-items: center; justify-content: center;
      font-size: 1.2rem;
    }
    .chat-header-info h1 { font-size: 1rem; font-weight: 600; }
    .chat-header-info p  { font-size: 0.78rem; color: #8b949e; }
    .status-dot {
      width: 8px; height: 8px; border-radius: 50%;
      background: #2ea043; display: inline-block; margin-right: 5px;
    }

    .messages {
      flex: 1; overflow-y: auto; padding: 20px 24px;
      display: flex; flex-direction: column; gap: 16px;
    }
    .messages::-webkit-scrollbar { width: 6px; }
    .messages::-webkit-scrollbar-track { background: transparent; }
    .messages::-webkit-scrollbar-thumb { background: #30363d; border-radius: 3px; }

    .msg { display: flex; gap: 10px; max-width: 78%; animation: msgIn 0.2s ease; }
    @keyframes msgIn { from { opacity:0; transform:translateY(6px) } to { opacity:1 } }

    .msg.user  { align-self: flex-end; flex-direction: row-reverse; }
    .msg.bot   { align-self: flex-start; }

    .msg-avatar {
      width: 32px; height: 32px; border-radius: 50%; flex-shrink: 0;
      display: flex; align-items: center; justify-content: center;
      font-size: 1rem; margin-top: 2px;
    }
    .msg.user .msg-avatar { background: #1f3a5c; }
    .msg.bot  .msg-avatar { background: #1f6feb22; border: 1px solid #1f6feb; }

    .msg-bubble {
      padding: 10px 14px; border-radius: 12px; font-size: 0.9rem;
      line-height: 1.55; max-width: 100%;
    }
    .msg.user .msg-bubble {
      background: #1f6feb; color: #fff;
      border-bottom-right-radius: 3px;
    }
    .msg.bot .msg-bubble {
      background: #161b22; border: 1px solid #30363d;
      border-bottom-left-radius: 3px; color: #e6edf3;
      white-space: pre-wrap;
    }
    .msg-time { font-size: 0.7rem; color: #8b949e; margin-top: 4px;
      text-align: right; }

    /* Typing indicator */
    .typing { display: none; align-self: flex-start; gap: 10px; }
    .typing.show { display: flex; }
    .typing-bubble {
      background: #161b22; border: 1px solid #30363d;
      border-radius: 12px; border-bottom-left-radius: 3px;
      padding: 12px 16px; display: flex; gap: 5px; align-items: center;
    }
    .typing-dot {
      width: 7px; height: 7px; border-radius: 50%; background: #58a6ff;
      animation: bounce 1.2s infinite;
    }
    .typing-dot:nth-child(2) { animation-delay: 0.2s; }
    .typing-dot:nth-child(3) { animation-delay: 0.4s; }
    @keyframes bounce {
      0%,60%,100% { transform: translateY(0); }
      30%          { transform: translateY(-6px); }
    }

    /* Input area */
    .input-area {
      padding: 16px 24px; border-top: 1px solid #30363d;
      display: flex; gap: 10px; align-items: flex-end;
    }
    .input-wrap { flex: 1; position: relative; }
    textarea#user-input {
      width: 100%; background: #21262d; border: 1px solid #30363d;
      border-radius: 10px; color: #e6edf3; padding: 12px 14px;
      font-size: 0.92rem; font-family: inherit; resize: none;
      outline: none; line-height: 1.5; max-height: 140px;
      transition: border-color 0.2s;
    }
    textarea#user-input:focus { border-color: #1f6feb; }
    textarea#user-input::placeholder { color: #484f58; }

    button#send-btn {
      padding: 12px 20px; background: #1f6feb; border: none;
      border-radius: 10px; color: white; font-size: 1rem;
      cursor: pointer; transition: background 0.2s; flex-shrink: 0;
    }
    button#send-btn:hover    { background: #388bfd; }
    button#send-btn:disabled { background: #21262d; cursor: not-allowed; color: #484f58; }

    .welcome-msg {
      text-align: center; padding: 40px 20px; color: #8b949e;
    }
    .welcome-msg h2 { font-size: 1.3rem; color: #e6edf3; margin-bottom: 8px; }
    .welcome-msg p  { font-size: 0.88rem; }
  </style>
</head>
<body>

<!-- Sidebar -->
<div class="sidebar" id="sidebar">
  <div class="sidebar-header">
    <h2>🧠 Memory Panel</h2>
    <p>Everything I know about you</p>
  </div>

  <div class="sidebar-section">
    <h3>Stats</h3>
    <div class="stats-row">
      <div class="stat-box"><div class="stat-val" id="s-msgs">0</div><div class="stat-lbl">Messages</div></div>
      <div class="stat-box"><div class="stat-val" id="s-mems">0</div><div class="stat-lbl">Memories</div></div>
      <div class="stat-box"><div class="stat-val" id="s-tops">0</div><div class="stat-lbl">Interests</div></div>
    </div>
  </div>

  <div class="sidebar-section">
    <h3>Your Profile</h3>
    <div id="profile-list"><span style="color:#8b949e;font-size:0.8rem">Chat to build your profile!</span></div>
  </div>

  <div class="sidebar-section">
    <h3>Top Interests</h3>
    <div id="interests-list"><span style="color:#8b949e;font-size:0.8rem">Mention topics to track them!</span></div>
  </div>

  <div class="sidebar-section" style="flex:1;overflow-y:auto">
    <h3>Stored Memories</h3>
    <div id="memories-list"><span style="color:#8b949e;font-size:0.8rem">Share things about yourself!</span></div>
  </div>

  <div class="sidebar-section">
    <h3>Quick Commands</h3>
    <div>
      <span class="cmd-chip" onclick="sendCmd('/memory')">/memory</span>
      <span class="cmd-chip" onclick="sendCmd('/interests')">/interests</span>
      <span class="cmd-chip" onclick="sendCmd('/history')">/history</span>
      <span class="cmd-chip" onclick="sendCmd('/help')">/help</span>
      <span class="cmd-chip" onclick="sendCmd('/forget')">/forget</span>
    </div>
  </div>
</div>

<!-- Chat Area -->
<div class="chat-area">
  <div class="chat-header">
    <div class="bot-avatar">🤖</div>
    <div class="chat-header-info">
      <h1>MemBot</h1>
      <p><span class="status-dot"></span>Online — remembering everything</p>
    </div>
  </div>

  <div class="messages" id="messages">
    <div class="welcome-msg">
      <h2>👋 Welcome to MemBot!</h2>
      <p>I remember everything you tell me — across sessions.<br>
         Tell me your name, what you're learning, or what you enjoy!</p>
    </div>
  </div>

  <div class="typing" id="typing">
    <div class="msg-avatar">🤖</div>
    <div class="typing-bubble">
      <div class="typing-dot"></div>
      <div class="typing-dot"></div>
      <div class="typing-dot"></div>
    </div>
  </div>

  <div class="input-area">
    <div class="input-wrap">
      <textarea id="user-input" rows="1" placeholder="Type a message… (Enter to send, Shift+Enter for newline)"></textarea>
    </div>
    <button id="send-btn" onclick="sendMessage()">➤</button>
  </div>
</div>

<script>
  const messagesEl = document.getElementById('messages');
  const inputEl    = document.getElementById('user-input');
  const typingEl   = document.getElementById('typing');

  // Auto-resize textarea
  inputEl.addEventListener('input', () => {
    inputEl.style.height = 'auto';
    inputEl.style.height = Math.min(inputEl.scrollHeight, 140) + 'px';
  });
  inputEl.addEventListener('keydown', e => {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); sendMessage(); }
  });

  function now() {
    return new Date().toLocaleTimeString([], {hour:'2-digit', minute:'2-digit'});
  }

  function addMessage(role, text) {
    const welcome = document.querySelector('.welcome-msg');
    if (welcome) welcome.remove();

    const div = document.createElement('div');
    div.className = `msg ${role}`;
    const avatar = role === 'user' ? '👤' : '🤖';
    div.innerHTML = `
      <div class="msg-avatar">${avatar}</div>
      <div>
        <div class="msg-bubble">${text.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')}</div>
        <div class="msg-time">${now()}</div>
      </div>`;
    messagesEl.appendChild(div);
    messagesEl.scrollTop = messagesEl.scrollHeight;
  }

  async function sendMessage(override) {
    const text = override || inputEl.value.trim();
    if (!text) return;

    addMessage('user', text);
    inputEl.value = '';
    inputEl.style.height = 'auto';
    document.getElementById('send-btn').disabled = true;
    typingEl.classList.add('show');
    messagesEl.scrollTop = messagesEl.scrollHeight;

    try {
      const res  = await fetch('/chat', {
        method: 'POST',
        headers: {'Content-Type':'application/json'},
        body: JSON.stringify({message: text})
      });
      const data = await res.json();
      typingEl.classList.remove('show');
      addMessage('bot', data.response || 'Sorry, something went wrong.');
      refreshSidebar();
    } catch(e) {
      typingEl.classList.remove('show');
      addMessage('bot', '⚠️ Connection error. Make sure the Flask server is running.');
    }

    document.getElementById('send-btn').disabled = false;
    inputEl.focus();
  }

  function sendCmd(cmd) { sendMessage(cmd); }

  async function refreshSidebar() {
    try {
      const res  = await fetch('/memory_data');
      const data = await res.json();

      document.getElementById('s-msgs').textContent = data.total_messages;
      document.getElementById('s-mems').textContent = data.memory_count;
      document.getElementById('s-tops').textContent = data.interests.length;

      // Profile
      const profEl = document.getElementById('profile-list');
      profEl.innerHTML = Object.keys(data.profile).length
        ? Object.entries(data.profile).map(([k,v]) =>
            `<div class="profile-item"><span class="profile-key">${k}</span><span class="profile-value">${v}</span></div>`
          ).join('')
        : '<span style="color:#8b949e;font-size:0.8rem">Chat to build your profile!</span>';

      // Interests
      const intEl = document.getElementById('interests-list');
      intEl.innerHTML = data.interests.length
        ? data.interests.map(([t,s]) => {
            const w = Math.min((s/10)*100, 100);
            return `<div class="interest-item">
              <div class="interest-top"><span class="interest-name">${t}</span><span class="interest-count">${s}x</span></div>
              <div class="interest-bar-bg"><div class="interest-bar" style="width:${w}%"></div></div>
            </div>`;
          }).join('')
        : '<span style="color:#8b949e;font-size:0.8rem">Mention topics to track them!</span>';

      // Memories
      const memEl = document.getElementById('memories-list');
      const allMems = Object.entries(data.memories).filter(([k]) => !data.profile[k]);
      memEl.innerHTML = allMems.length
        ? allMems.map(([cat, facts]) =>
            `<div style="margin-bottom:8px">
               <div style="font-size:0.72rem;color:#8b949e;text-transform:uppercase;margin-bottom:4px">${cat}</div>
               ${facts.slice(0,3).map(f => `<span class="memory-chip">${f}</span>`).join('')}
             </div>`
          ).join('')
        : '<span style="color:#8b949e;font-size:0.8rem">Share things about yourself!</span>';

    } catch(e) { /* silent */ }
  }

  // Initial sidebar load
  refreshSidebar();
  setInterval(refreshSidebar, 5000);
</script>
</body>
</html>
"""

@app.route("/")
def index():
    return render_template_string(HTML)

@app.route("/chat", methods=["POST"])
def chat():
    data    = request.get_json()
    message = data.get("message", "").strip()
    if not message:
        return jsonify({"error": "Empty message"}), 400
    response = generate_response(message)
    return jsonify({"response": response})

@app.route("/memory_data")
def memory_data():
    profile   = get_all_profile()
    interests = get_top_interests(8)
    memories  = get_all_memories_grouped()
    total     = get_total_messages()
    mem_count = sum(len(v) for v in memories.values())
    return jsonify({
        "profile"        : profile,
        "interests"      : [[t, s] for t, s in interests],
        "memories"       : memories,
        "total_messages" : total,
        "memory_count"   : mem_count,
    })

if __name__ == "__main__":
    print("🚀 Starting MemBot Web App...")
    print("   Open http://127.0.0.1:5000 in your browser\n")
    app.run(debug=True, port=5000)
