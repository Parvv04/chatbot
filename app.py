from flask import Flask, render_template, request, jsonify, session
from groq import Groq
from dotenv import load_dotenv
import os
import uuid
from datetime import datetime

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "default-secret-key-change-in-production")

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

# In-memory storage for active sessions (use a database in production)
chat_sessions = {}

@app.route("/")
def home():
    # Generate a new session ID for each new user/visit
    if 'session_id' not in session:
        session['session_id'] = str(uuid.uuid4())
        session['created_at'] = datetime.now().isoformat()
    
    session_id = session['session_id']
    
    # Initialize new chat session if it doesn't exist
    if session_id not in chat_sessions:
        chat_sessions[session_id] = []
    
    return render_template("index.html", session_id=session_id)

@app.route("/chat", methods=["POST"])
def chat():
    if 'session_id' not in session:
        return jsonify({"reply": "Session expired. Please refresh the page.", "error": True})
    
    session_id = session['session_id']
    
    # Get or initialize chat history for this session
    if session_id not in chat_sessions:
        chat_sessions[session_id] = []
    
    chat_history = chat_sessions[session_id]
    
    user_msg = request.json.get("message")
    
    # Check if user wants to clear history
    if user_msg.lower() in ['/clear', '/new', '/reset']:
        chat_sessions[session_id] = []
        return jsonify({
            "reply": "✅ Chat history cleared! Starting a fresh conversation.",
            "history_cleared": True
        })
    
    # Append user message
    chat_history.append({"role": "user", "content": user_msg})
    
    model_name = os.getenv("GROQ_MODEL")
    
    try:
        completion = client.chat.completions.create(
            model=model_name,
            messages=chat_history,
        )
        
        bot_reply = completion.choices[0].message.content
        
        # Append bot message
        chat_history.append({"role": "assistant", "content": bot_reply})
        
        # Update session storage
        chat_sessions[session_id] = chat_history
        
        return jsonify({
            "reply": bot_reply,
            "session_id": session_id[:8]  # Send first 8 chars for display
        })
        
    except Exception as e:
        return jsonify({"reply": f"Error: {str(e)}", "error": True})

@app.route("/history", methods=["GET"])
def get_history():
    """Get chat history for current session"""
    if 'session_id' not in session:
        return jsonify({"history": []})
    
    session_id = session['session_id']
    history = chat_sessions.get(session_id, [])
    return jsonify({"history": history})

@app.route("/clear", methods=["POST"])
def clear_history():
    """Clear chat history for current session"""
    if 'session_id' not in session:
        return jsonify({"success": False})
    
    session_id = session['session_id']
    chat_sessions[session_id] = []
    return jsonify({"success": True})

if __name__ == "__main__":
    app.run(debug=True)