from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import sqlite3
from datetime import datetime

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

conn = sqlite3.connect("ekox.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id TEXT PRIMARY KEY,
    balance INTEGER DEFAULT 0,
    hourly_click INTEGER DEFAULT 0,
    last_hour TEXT
)
""")
conn.commit()

class User(BaseModel):
    user_id: str

@app.post("/start")
def start(user: User):
    cursor.execute("SELECT user_id FROM users WHERE user_id=?", (user.user_id,))
    if not cursor.fetchone():
        cursor.execute(
            "INSERT INTO users VALUES (?,0,0,?)",
            (user.user_id, datetime.now().strftime("%Y-%m-%d %H"))
        )
        conn.commit()
    return {"ok": True}

@app.post("/click")
def click(user: User):
    cursor.execute(
        "SELECT balance, hourly_click, last_hour FROM users WHERE user_id=?",
        (user.user_id,)
    )
    row = cursor.fetchone()
    if not row:
        return {"error": "user not found"}

    balance, hourly, last_hour = row
    now_hour = datetime.now().strftime("%Y-%m-%d %H")

    if last_hour != now_hour:
        hourly = 0

    if hourly >= 1000:
        return {"error": "limit"}

    balance += 1
    hourly += 1

    cursor.execute("""
        UPDATE users
        SET balance=?, hourly_click=?, last_hour=?
        WHERE user_id=?
    """, (balance, hourly, now_hour, user.user_id))
    conn.commit()

    return {"balance": balance}

@app.get("/balance/{user_id}")
def balance(user_id: str):
    cursor.execute("SELECT balance FROM users WHERE user_id=?", (user_id,))
    row = cursor.fetchone()
    return {"balance": row[0] if row else 0}
