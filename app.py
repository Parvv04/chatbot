# app.py
from flask import Flask, render_template, request, jsonify, session, g
from groq import Groq
from dotenv import load_dotenv
import os
import uuid
from datetime import datetime
import sqlite3
from contextlib import closing
import json

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "default-secret-key-change-in-production")

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

# Database configuration
DATABASE = 'chat_history.db'

def get_db():
    """Get database connection"""
    if 'db' not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db

def init_db():
    """Initialize database with required tables"""
    with app.app_context():
        db = get_db()
        with app.open_resource('schema.sql', mode='r') as f:
            db.cursor().executescript(f.read())
        db.commit()

@app.teardown_appcontext
def close_db(error):
    """Close database connection"""
    if hasattr(g, 'db'):
        g.db.close()

# Create schema.sql file
def create_schema_file():
    schema = """
    CREATE TABLE IF NOT EXISTS sessions (
        id TEXT PRIMARY KEY,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        last_active TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    
    CREATE TABLE IF NOT EXISTS messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id TEXT NOT NULL,
        role TEXT NOT NULL,
        content TEXT NOT NULL,
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (session_id) REFERENCES sessions (id) ON DELETE CASCADE
    );
    
    CREATE INDEX IF NOT EXISTS idx_session_id ON messages (session_id);
    CREATE INDEX IF NOT EXISTS idx_timestamp ON messages (timestamp);
    """
    with open('schema.sql', 'w') as f:
        f.write(schema)

# Run this once to create schema file
create_schema_file()

# Initialize database if not exists
if not os.path.exists(DATABASE):
    init_db()
else:
    # Check if tables exist
    db = sqlite3.connect(DATABASE)
    cursor = db.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='sessions'")
    if not cursor.fetchone():
        init_db()
    db.close()

@app.route("/")
def home():
    # Generate a new session ID for each new user/visit
    if 'session_id' not in session:
        session['session_id'] = str(uuid.uuid4())
        session['created_at'] = datetime.now().isoformat()
    
    session_id = session['session_id']
    
    # Store session in database
    db = get_db()
    cursor = db.cursor()
    
    # Check if session exists
    cursor.execute("SELECT id FROM sessions WHERE id = ?", (session_id,))
    if not cursor.fetchone():
        cursor.execute(
            "INSERT INTO sessions (id, created_at) VALUES (?, ?)",
            (session_id, session['created_at'])
        )
        db.commit()
    else:
        # Update last active time
        cursor.execute(
            "UPDATE sessions SET last_active = CURRENT_TIMESTAMP WHERE id = ?",
            (session_id,)
        )
        db.commit()
    
    return render_template("index.html", session_id=session_id)

@app.route("/chat", methods=["POST"])
def chat():
    if 'session_id' not in session:
        return jsonify({"reply": "Session expired. Please refresh the page.", "error": True})
    
    session_id = session['session_id']
    user_msg = request.json.get("message")
    
    # Check if user wants to clear history
    if user_msg.lower() in ['/clear', '/new', '/reset']:
        db = get_db()
        cursor = db.cursor()
        cursor.execute("DELETE FROM messages WHERE session_id = ?", (session_id,))
        db.commit()
        
        # Update session last active
        cursor.execute(
            "UPDATE sessions SET last_active = CURRENT_TIMESTAMP WHERE id = ?",
            (session_id,)
        )
        db.commit()
        
        return jsonify({
            "reply": "✅ Chat history cleared! Starting a fresh conversation.",
            "history_cleared": True
        })
    
    # Store user message
    db = get_db()
    cursor = db.cursor()
    
    # Get recent chat history (last 10 messages for context)
    cursor.execute(
        "SELECT role, content FROM messages WHERE session_id = ? ORDER BY timestamp LIMIT 10",
        (session_id,)
    )
    recent_history = [{"role": row[0], "content": row[1]} for row in cursor.fetchall()]
    
    # Append new user message
    recent_history.append({"role": "user", "content": user_msg})
    
    # Store user message in database
    cursor.execute(
        "INSERT INTO messages (session_id, role, content) VALUES (?, ?, ?)",
        (session_id, "user", user_msg)
    )
    db.commit()
    
    model_name = os.getenv("GROQ_MODEL")
    
    try:
        completion = client.chat.completions.create(
            model=model_name,
            messages=recent_history,
        )
        
        bot_reply = completion.choices[0].message.content
        
        # Store bot response in database
        cursor.execute(
            "INSERT INTO messages (session_id, role, content) VALUES (?, ?, ?)",
            (session_id, "assistant", bot_reply)
        )
        
        # Update session last active
        cursor.execute(
            "UPDATE sessions SET last_active = CURRENT_TIMESTAMP WHERE id = ?",
            (session_id,)
        )
        db.commit()
        
        return jsonify({
            "reply": bot_reply,
            "session_id": session_id[:8]
        })
        
    except Exception as e:
        return jsonify({"reply": f"Error: {str(e)}", "error": True})

@app.route("/history", methods=["GET"])
def get_history():
    """Get chat history for current session"""
    if 'session_id' not in session:
        return jsonify({"history": []})
    
    session_id = session['session_id']
    db = get_db()
    cursor = db.cursor()
    
    cursor.execute(
        "SELECT role, content, timestamp FROM messages WHERE session_id = ? ORDER BY timestamp",
        (session_id,)
    )
    
    history = []
    for row in cursor.fetchall():
        history.append({
            "role": row[0],
            "content": row[1],
            "timestamp": row[2]
        })
    
    return jsonify({"history": history})

@app.route("/clear", methods=["POST"])
def clear_history():
    """Clear chat history for current session"""
    if 'session_id' not in session:
        return jsonify({"success": False})
    
    session_id = session['session_id']
    db = get_db()
    cursor = db.cursor()
    
    cursor.execute("DELETE FROM messages WHERE session_id = ?", (session_id,))
    
    # Update session last active
    cursor.execute(
        "UPDATE sessions SET last_active = CURRENT_TIMESTAMP WHERE id = ?",
        (session_id,)
    )
    db.commit()
    
    return jsonify({"success": True})

@app.route("/sessions", methods=["GET"])
def list_sessions():
    """List all sessions (for admin/testing)"""
    db = get_db()
    cursor = db.cursor()
    
    cursor.execute("""
        SELECT s.id, s.created_at, s.last_active, 
               COUNT(m.id) as message_count
        FROM sessions s
        LEFT JOIN messages m ON s.id = m.session_id
        GROUP BY s.id
        ORDER BY s.last_active DESC
        LIMIT 50
    """)
    
    sessions = []
    for row in cursor.fetchall():
        sessions.append({
            "id": row[0],
            "created_at": row[1],
            "last_active": row[2],
            "message_count": row[3]
        })
    
    return jsonify({"sessions": sessions})

if __name__ == "__main__":
    app.run(debug=True)