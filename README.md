# 🤖 AI Chatbot

A modern, full-featured AI chatbot web application built with Flask and Groq API that remembers conversations and stores chat history in a database.

![Chatbot Demo](https://img.shields.io/badge/Demo-Live-brightgreen)
![Python](https://img.shields.io/badge/Python-3.8%2B-blue)
![Flask](https://img.shields.io/badge/Flask-2.3%2B-lightgrey)
![License](https://img.shields.io/badge/License-MIT-green)

---

## ✨ Features

### 🎯 **Core Features**

* **Persistent Chat History** stored in SQLite database
* **Multiple Chat Sessions** with easy switching
* **AI Memory** — remembers context within each session
* **Real-time Chat UI** with typing indicator
* **Chat Search** by title
* **Export Chats** as JSON

### 🛠️ **Technical Features**

* **Flask** backend, **SQLite** database
* **Pure HTML/CSS/JS** frontend
* **Groq API Integration** with multi-model support
* **Secure Sessions**
* **Optimized DB schema**

---

## 📸 Screenshot

<img width="2560" height="1600" alt="image" src="https://github.com/user-attachments/assets/649b4c17-d30d-4ea5-ba5a-9267a50e8b4d" />

---

## 🚀 Quick Start

### Prerequisites

* Python 3.8+
* Groq API Key → [https://console.groq.com](https://console.groq.com)
* Git

### Installation

1. **Clone**

```bash
git clone https://github.com/Parvv04/ai-chatbot.git
cd ai-chatbot
```

2. **Create Virtual Environment**

```bash
# Windows
python -m venv .venv
.venv\Scripts\activate

# macOS/Linux
python3 -m venv .venv
source .venv/bin/activate
```

3. **Install Dependencies**

```bash
pip install -r requirements.txt
```

4. **Add Environment Variables**
   Create `.env`:

```env
GROQ_API_KEY=your_groq_api_key_here
FLASK_SECRET_KEY=your_secret_key_here
GROQ_MODEL=llama3-8b-8192
```

5. **Run the App**

```bash
python app.py
```

6. **Open in Browser**

```
http://localhost:5001
```

---

## ⚙️ Configuration

### `.env` settings

```env
GROQ_API_KEY=your_groq_api_key_here
FLASK_SECRET_KEY=random_secure_string
GROQ_MODEL=llama3-8b-8192
```

## 📁 Project Structure

```
ai-chatbot/
├── app.py
├── templates/
     └──  index.html
├── chat_history.db
├── requirements.txt
├── .env
└── README.md
```

### Database Schema

```sql
chats (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    title TEXT DEFAULT 'New Chat',
    created_at INTEGER,
    updated_at INTEGER
);

messages (
    id INTEGER PRIMARY KEY,
    chat_id TEXT NOT NULL,
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    timestamp INTEGER
);
```

---

## 🎮 Usage Guide

### New Chat

* Click **New Chat**
* Type a message
* Press **Enter** to send

### Manage Chats

* Click chat to switch
* Click title to rename
* Delete using trash icon
* Search using sidebar bar
* Export via **Export** button

### Keyboard Shortcuts

| Key           | Action            |
| ------------- | ----------------- |
| Enter         | Send message      |
| Shift + Enter | New line          |

---

## 🔧 API Endpoints

| Endpoint           | Method | Description      |
| ------------------ | ------ | ---------------- |
| `/`                | GET    | Main UI          |
| `/chats`           | GET    | List chats       |
| `/chat/new`        | POST   | Create chat      |
| `/chat/<id>`       | GET    | Fetch messages   |
| `/chat/send`       | POST   | Send + AI reply  |
| `/chat/<id>/title` | PUT    | Update title     |
| `/chat/<id>`       | DELETE | Delete chat      |
| `/export/<id>`     | GET    | Export chat      |
| `/chat/current`    | POST   | Set current chat |
| `/chat/current`    | GET    | Get current ID   |

---

## 🧪 Testing

### Quick Commands

```bash
curl http://localhost:5001/test-db
curl http://localhost:5001/export/CHAT_ID > chat.json
curl http://localhost:5001/chats
```

### Manual Tests

* Create/delete chats
* Search chats
* Rename chat
* Export JSON
* Verify AI remembers context

---

## 🚀 Deployment

### Environment Variables

```bash
export GROQ_API_KEY=your_key
export FLASK_SECRET_KEY=secure_string
```

### Docker (Optional)

```dockerfile
FROM python:3.9-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:5001", "app:app"]
```

---

## 🔮 Future Roadmap

### Upcoming

* [ ] User authentication
* [ ] Edit/regenerate messages
* [ ] File attachments
* [ ] Voice I/O
* [ ] Markdown rendering
* [ ] Syntax highlighting
* [ ] Themes
* [ ] Analytics

### Ideas

* Full-text message search
* Chat folders
* Multi-model conversation mode
* Prompt templates
* Shared chats
* REST API mode
* WebSocket streaming
* Mobile App

---

## 📊 Performance

* Last 20 messages sent per request
* ~100MB RAM usage
* ~1MB per 1000 messages

### Optimizations

* DB indexing
* Redis caching (optional)
* Periodic DB cleanup

---

## 🤝 Contributing

1. Fork
2. Create feature branch
3. Commit
4. Push
5. PR

### Dev Setup

```bash
pip install -r requirements-dev.txt
pytest
black app.py
```

---

## 📝 License

Licensed under **MIT License**.

---

## 🙏 Acknowledgments

* Groq
* Flask
* SQLite
* All contributors

---

⭐ **If you found this useful, please star the repo!**

---

**Happy Chatting! 🎉**
