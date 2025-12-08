import sqlite3

conn = sqlite3.connect('chat_history.db')
cur = conn.cursor()

cur.execute("SELECT name, sql FROM sqlite_master WHERE type='table'")
print('TABLES:', cur.fetchall())

cur.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='messages'")
print('MESSAGES CREATE:', cur.fetchone())

cur.execute("PRAGMA table_info(messages)")
print('MESSAGES COLUMNS:', cur.fetchall())

conn.close()
