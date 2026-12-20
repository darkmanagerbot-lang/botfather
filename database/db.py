import sqlite3
from pathlib import Path
DB_PATH = Path(__file__).resolve().parent / "factory.db"

def connect():
    db = sqlite3.connect(DB_PATH)
    db.execute("PRAGMA foreign_keys=ON")
    return db

def init_db():
    with connect() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS users(
            user_id INTEGER PRIMARY KEY, created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
        db.execute("""CREATE TABLE IF NOT EXISTS sessions(
            user_id INTEGER PRIMARY KEY, step TEXT NOT NULL, data TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(user_id) ON DELETE CASCADE)""")
        db.execute("""CREATE TABLE IF NOT EXISTS communities(
            id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
            group_id INTEGER NOT NULL, title TEXT NOT NULL, url TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(user_id))""")

def add_user(uid):
    with connect() as db:
        db.execute("INSERT OR IGNORE INTO users(user_id) VALUES(?)", (uid,))

def set_state(uid, step, data):
    import json
    add_user(uid)
    with connect() as db:
        db.execute("INSERT OR REPLACE INTO sessions(user_id,step,data) VALUES(?,?,?)",
                   (uid, step, json.dumps(data, ensure_ascii=False)))

def get_state(uid):
    import json
    with connect() as db:
        row = db.execute("SELECT step,data FROM sessions WHERE user_id=?", (uid,)).fetchone()
    return {"step": row[0], "data": json.loads(row[1])} if row else None

def clear_state(uid):
    with connect() as db:
        db.execute("DELETE FROM sessions WHERE user_id=?", (uid,))

def save_group(uid, gid, title, url):
    add_user(uid)
    with connect() as db:
        db.execute("INSERT INTO communities(user_id,group_id,title,url) VALUES(?,?,?,?)",
                   (uid, gid, title, url))

def get_groups(uid):
    with connect() as db:
        return db.execute("SELECT title,group_id,url FROM communities WHERE user_id=? ORDER BY id DESC",
                          (uid,)).fetchall()
