from fastapi import FastAPI, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from datetime import datetime
import sqlite3
import secrets

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

DB_FILE = "app.db"

def get_db():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL COLLATE NOCASE,
            token TEXT UNIQUE NOT NULL,
            invite_code TEXT UNIQUE NOT NULL,
            partner_id INTEGER
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sender_id INTEGER NOT NULL,
            receiver_id INTEGER NOT NULL,
            text TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()

init_db()

def get_user(token):
    if not token:
        raise HTTPException(status_code=401, detail="Missing token")
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE token = ?", (token,)).fetchone()
    conn.close()
    if user is None:
        raise HTTPException(status_code=401, detail="Invalid token")
    return user

@app.get("/")
def home():
    return {"messaggio": "Messaggi bissa attivi"}

class Registration(BaseModel):
    username: str

@app.post("/register")
def register(reg: Registration):
    name = reg.username.strip()
    if len(name) < 3 or len(name) > 30:
        raise HTTPException(status_code=400, detail="The username needs 3 to 30 characters")

    token = secrets.token_urlsafe(32)
    invite_code = secrets.token_hex(4).upper()

    conn = get_db()
    try:
        conn.execute(
            "INSERT INTO users (username, token, invite_code) VALUES (?, ?, ?)",
            (name, token, invite_code),
        )
        conn.commit()
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="This username is already taken")
    finally:
        conn.close()

    return {"username": name, "token": token, "invite_code": invite_code}

@app.get("/me")
def me(x_token: str = Header(default=None)):
    user = get_user(x_token)
    partner_name = None
    if user["partner_id"] is not None:
        conn = get_db()
        partner = conn.execute(
            "SELECT username FROM users WHERE id = ?", (user["partner_id"],)
        ).fetchone()
        conn.close()
        if partner:
            partner_name = partner["username"]
    return {
        "username": user["username"],
        "invite_code": user["invite_code"],
        "partner": partner_name,
    }

class Pairing(BaseModel):
    invite_code: str

@app.post("/pair")
def pair(data: Pairing, x_token: str = Header(default=None)):
    user = get_user(x_token)
    code = data.invite_code.strip().upper()

    conn = get_db()
    try:
        other = conn.execute(
            "SELECT * FROM users WHERE invite_code = ?", (code,)
        ).fetchone()
        if other is None:
            raise HTTPException(status_code=404, detail="No user with this code")
        if other["id"] == user["id"]:
            raise HTTPException(status_code=400, detail="You can't pair with yourself")
        if user["partner_id"] is not None or other["partner_id"] is not None:
            raise HTTPException(status_code=409, detail="One of you is already paired")

        conn.execute("UPDATE users SET partner_id = ? WHERE id = ?", (other["id"], user["id"]))
        conn.execute("UPDATE users SET partner_id = ? WHERE id = ?", (user["id"], other["id"]))
        conn.commit()
    finally:
        conn.close()

    return {"partner": other["username"]}

class NewMessage(BaseModel):
    text: str

@app.get("/messages")
def get_messages(x_token: str = Header(default=None)):
    user = get_user(x_token)
    if user["partner_id"] is None:
        raise HTTPException(status_code=400, detail="Not paired yet")

    conn = get_db()
    rows = conn.execute("""
        SELECT m.id, m.text, m.created_at, m.sender_id, u.username AS author
        FROM messages m
        JOIN users u ON u.id = m.sender_id
        WHERE (m.sender_id = ? AND m.receiver_id = ?)
           OR (m.sender_id = ? AND m.receiver_id = ?)
        ORDER BY m.id
    """, (user["id"], user["partner_id"], user["partner_id"], user["id"])).fetchall()
    conn.close()

    return [
        {
            "id": r["id"],
            "text": r["text"],
            "author": r["author"],
            "date": r["created_at"],
            "mine": r["sender_id"] == user["id"],
        }
        for r in rows
    ]

@app.post("/messages")
def send_message(msg: NewMessage, x_token: str = Header(default=None)):
    user = get_user(x_token)
    if user["partner_id"] is None:
        raise HTTPException(status_code=400, detail="Not paired yet")

    text = msg.text.strip()
    if not text or len(text) > 1000:
        raise HTTPException(status_code=400, detail="The message must have 1 to 1000 characters")

    conn = get_db()
    conn.execute(
        "INSERT INTO messages (sender_id, receiver_id, text, created_at) VALUES (?, ?, ?, ?)",
        (user["id"], user["partner_id"], text, datetime.now().strftime("%d/%m/%Y %H:%M")),
    )
    conn.commit()
    conn.close()
    return {"ok": True}