# app.py - UPDATED TIMESTAMP HANDLING
from flask import Flask, render_template, request, jsonify, session, g
from groq import Groq
from dotenv import load_dotenv
import os
import uuid
from datetime import datetime, timezone
import sqlite3
from contextlib import closing
import time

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

@app.teardown_appcontext
def close_db(error):
    """Close database connection"""
    if hasattr(g, 'db'):
        g.db.close()

def init_db():
    """Initialize database with required tables"""
    db = get_db()
    cursor = db.cursor()
    
    # First check if tables exist
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='chats'")
    if cursor.fetchone() is None:
        # Create chats table first
        cursor.execute('''
            CREATE TABLE chats (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                title TEXT NOT NULL DEFAULT 'New Chat',
                created_at INTEGER DEFAULT (strftime('%s', 'now')),
                updated_at INTEGER DEFAULT (strftime('%s', 'now'))
            )
        ''')
        
        # Create messages table
        cursor.execute('''
            CREATE TABLE messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chat_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                timestamp INTEGER DEFAULT (strftime('%s', 'now')),
                FOREIGN KEY (chat_id) REFERENCES chats (id) ON DELETE CASCADE
            )
        ''')
        
        # Create indexes
        cursor.execute('CREATE INDEX idx_user_id ON chats (user_id)')
        cursor.execute('CREATE INDEX idx_chat_id ON messages (chat_id)')
        
        db.commit()
        print("Database tables created successfully.")
    else:
        print("Database tables already exist.")

# Initialize database on startup
with app.app_context():
    init_db()

def get_user_id():
    """Get or create user identifier from session"""
    if 'user_id' not in session:
        session['user_id'] = str(uuid.uuid4())
    return session['user_id']

def generate_chat_title(first_message):
    """Generate a title from the first user message"""
    if not first_message:
        return "New Chat"
    
    # Take first 30 characters or first sentence
    first_message = first_message.strip()
    if len(first_message) > 30:
        return first_message[:30] + "..."
    return first_message

def format_timestamp(ts):
    """Convert timestamp to human readable format"""
    if not ts:
        return ""
    try:
        # Convert to datetime object
        dt = datetime.fromtimestamp(ts)
        return dt.strftime('%Y-%m-%d %H:%M:%S')
    except:
        return ""

def get_current_timestamp():
    """Get current timestamp in seconds"""
    return int(time.time())

@app.route("/")
def home():
    user_id = get_user_id()
    db = get_db()
    cursor = db.cursor()
    
    # Get user's chat list with formatted timestamps
    cursor.execute('''
        SELECT id, title, created_at, updated_at 
        FROM chats 
        WHERE user_id = ? 
        ORDER BY updated_at DESC
    ''', (user_id,))
    
    chats = []
    for row in cursor.fetchall():
        chats.append({
            'id': row['id'],
            'title': row['title'],
            'created_at': row['created_at'],
            'updated_at': row['updated_at'],
            'created_at_formatted': format_timestamp(row['created_at']),
            'updated_at_formatted': format_timestamp(row['updated_at'])
        })
    
    # Create a default chat if none exists
    if not chats:
        new_chat_id = str(uuid.uuid4())
        current_ts = get_current_timestamp()
        cursor.execute('''
            INSERT INTO chats (id, user_id, title, created_at, updated_at) 
            VALUES (?, ?, ?, ?, ?)
        ''', (new_chat_id, user_id, 'New Chat', current_ts, current_ts))
        db.commit()
        chats = [{
            'id': new_chat_id, 
            'title': 'New Chat',
            'created_at': current_ts,
            'updated_at': current_ts
        }]
        session['current_chat_id'] = new_chat_id
    else:
        # Set current chat to the most recent one
        current_chat_id = chats[0]['id']
        session['current_chat_id'] = current_chat_id
    
    return render_template("index.html", 
                         user_id=user_id[:8],
                         chats=chats,
                         current_chat_id=session.get('current_chat_id'))

@app.route("/chats", methods=["GET"])
def get_chats():
    """Get all chats for current user"""
    user_id = get_user_id()
    db = get_db()
    cursor = db.cursor()
    
    cursor.execute('''
        SELECT id, title, created_at, updated_at 
        FROM chats 
        WHERE user_id = ? 
        ORDER BY updated_at DESC
    ''', (user_id,))
    
    chats = []
    for row in cursor.fetchall():
        chats.append({
            'id': row['id'],
            'title': row['title'],
            'created_at': row['created_at'],
            'updated_at': row['updated_at'],
            'updated_at_formatted': format_timestamp(row['updated_at'])
        })
    
    return jsonify({"chats": chats})

@app.route("/chat/new", methods=["POST"])
def new_chat():
    """Create a new chat session"""
    user_id = get_user_id()
    db = get_db()
    cursor = db.cursor()
    
    new_chat_id = str(uuid.uuid4())
    current_ts = get_current_timestamp()
    
    cursor.execute('''
        INSERT INTO chats (id, user_id, title, created_at, updated_at) 
        VALUES (?, ?, ?, ?, ?)
    ''', (new_chat_id, user_id, 'New Chat', current_ts, current_ts))
    db.commit()
    
    session['current_chat_id'] = new_chat_id
    
    return jsonify({
        "success": True,
        "chat_id": new_chat_id,
        "title": "New Chat"
    })

@app.route("/chat/<chat_id>", methods=["GET"])
def get_chat(chat_id):
    """Get messages for a specific chat"""
    user_id = get_user_id()
    db = get_db()
    cursor = db.cursor()
    
    # Verify chat belongs to user
    cursor.execute('SELECT id FROM chats WHERE id = ? AND user_id = ?', (chat_id, user_id))
    if not cursor.fetchone():
        return jsonify({"error": "Chat not found"}), 404
    
    # Get messages
    cursor.execute('''
        SELECT role, content, timestamp 
        FROM messages 
        WHERE chat_id = ? 
        ORDER BY timestamp ASC
    ''', (chat_id,))
    
    messages = []
    for row in cursor.fetchall():
        messages.append({
            "role": row[0],
            "content": row[1],
            "timestamp": row[2]
        })
    
    # Update current chat in session
    session['current_chat_id'] = chat_id
    
    return jsonify({
        "messages": messages,
        "chat_id": chat_id
    })

@app.route("/chat/send", methods=["POST"])
def send_message():
    """Send a message in the current chat"""
    if 'current_chat_id' not in session:
        return jsonify({"error": "No active chat"}), 400
    
    chat_id = session['current_chat_id']
    user_id = get_user_id()
    user_msg = request.json.get("message")
    
    if not user_msg:
        return jsonify({"error": "Message is required"}), 400
    
    db = get_db()
    cursor = db.cursor()
    
    # Verify chat belongs to user
    cursor.execute('SELECT id, title FROM chats WHERE id = ? AND user_id = ?', (chat_id, user_id))
    chat = cursor.fetchone()
    if not chat:
        return jsonify({"error": "Chat not found"}), 404
    
    current_ts = get_current_timestamp()
    
    # Update chat title if it's still "New Chat" and this is the first user message
    cursor.execute('SELECT COUNT(*) FROM messages WHERE chat_id = ?', (chat_id,))
    message_count = cursor.fetchone()[0]
    
    if message_count == 0:
        # Generate title from first message
        title = generate_chat_title(user_msg)
        cursor.execute('UPDATE chats SET title = ?, updated_at = ? WHERE id = ?', 
                      (title, current_ts, chat_id))
    
    # Store user message in database
    cursor.execute('''
        INSERT INTO messages (chat_id, role, content, timestamp) 
        VALUES (?, ?, ?, ?)
    ''', (chat_id, "user", user_msg, current_ts))
    
    try:
        # Get ALL previous messages for this chat for context (chatbot memory)
        cursor.execute('''
            SELECT role, content 
            FROM messages 
            WHERE chat_id = ? 
            ORDER BY timestamp ASC
        ''', (chat_id,))
        
        all_messages = cursor.fetchall()
        conversation_history = [{"role": row[0], "content": row[1]} for row in all_messages]
        
        # If conversation is too long, keep only last 20 messages to avoid token limits
        MAX_MESSAGES = 20
        if len(conversation_history) > MAX_MESSAGES:
            conversation_history = conversation_history[-MAX_MESSAGES:]
        
        # Get AI response with full conversation context
        model_name = os.getenv("GROQ_MODEL", "llama3-8b-8192")
        completion = client.chat.completions.create(
            model=model_name,
            messages=conversation_history,
            temperature=0.7,
            max_tokens=1024,
        )
        
        bot_reply = completion.choices[0].message.content
        
        # Store bot response
        cursor.execute('''
            INSERT INTO messages (chat_id, role, content, timestamp) 
            VALUES (?, ?, ?, ?)
        ''', (chat_id, "assistant", bot_reply, current_ts))
        
        # Update chat's updated_at timestamp
        cursor.execute('UPDATE chats SET updated_at = ? WHERE id = ?', (current_ts, chat_id))
        
        db.commit()
        
        return jsonify({
            "reply": bot_reply,
            "chat_id": chat_id
        })
        
    except Exception as e:
        db.rollback()
        return jsonify({"error": str(e)}), 500

@app.route("/chat/<chat_id>/title", methods=["PUT"])
def update_chat_title(chat_id):
    """Update chat title"""
    user_id = get_user_id()
    new_title = request.json.get("title", "").strip()
    
    if not new_title:
        return jsonify({"error": "Title is required"}), 400
    
    db = get_db()
    cursor = db.cursor()
    
    current_ts = get_current_timestamp()
    cursor.execute('''
        UPDATE chats 
        SET title = ?, updated_at = ? 
        WHERE id = ? AND user_id = ?
    ''', (new_title, current_ts, chat_id, user_id))
    
    if cursor.rowcount == 0:
        return jsonify({"error": "Chat not found"}), 404
    
    db.commit()
    
    return jsonify({"success": True, "title": new_title})

@app.route("/chat/<chat_id>", methods=["DELETE"])
def delete_chat(chat_id):
    """Delete a chat"""
    user_id = get_user_id()
    db = get_db()
    cursor = db.cursor()
    
    cursor.execute('DELETE FROM chats WHERE id = ? AND user_id = ?', (chat_id, user_id))
    
    if cursor.rowcount == 0:
        return jsonify({"error": "Chat not found"}), 404
    
    db.commit()
    
    # If we deleted the current chat, create a new one
    if session.get('current_chat_id') == chat_id:
        new_chat_id = str(uuid.uuid4())
        current_ts = get_current_timestamp()
        cursor.execute('''
            INSERT INTO chats (id, user_id, title, created_at, updated_at) 
            VALUES (?, ?, ?, ?, ?)
        ''', (new_chat_id, user_id, 'New Chat', current_ts, current_ts))
        db.commit()
        session['current_chat_id'] = new_chat_id
        
        return jsonify({
            "success": True,
            "new_chat_id": new_chat_id,
            "message": "Chat deleted. New chat created."
        })
    
    return jsonify({"success": True})

@app.route("/chat/current", methods=["POST"])
def set_current_chat():
    """Set current chat ID"""
    data = request.json
    chat_id = data.get('chat_id')
    if chat_id:
        session['current_chat_id'] = chat_id
        return jsonify({"success": True})
    return jsonify({"error": "No chat ID provided"}), 400

@app.route("/chat/current", methods=["GET"])
def get_current_chat():
    """Get current chat ID"""
    chat_id = session.get('current_chat_id')
    return jsonify({"current_chat_id": chat_id})

@app.route("/export/<chat_id>", methods=["GET"])
def export_chat(chat_id):
    """Export chat as JSON"""
    user_id = get_user_id()
    db = get_db()
    cursor = db.cursor()
    
    # Verify chat belongs to user
    cursor.execute('SELECT title FROM chats WHERE id = ? AND user_id = ?', (chat_id, user_id))
    chat = cursor.fetchone()
    if not chat:
        return jsonify({"error": "Chat not found"}), 404
    
    # Get all messages
    cursor.execute('''
        SELECT role, content, timestamp 
        FROM messages 
        WHERE chat_id = ? 
        ORDER BY timestamp ASC
    ''', (chat_id,))
    
    messages = []
    for row in cursor.fetchall():
        messages.append({
            "role": row[0],
            "content": row[1],
            "timestamp": format_timestamp(row[2])
        })
    
    return jsonify({
        "chat_id": chat_id,
        "title": chat[0],
        "messages": messages,
        "exported_at": datetime.now().isoformat()
    })

if __name__ == "__main__":
    app.run(debug=True, port=5001)