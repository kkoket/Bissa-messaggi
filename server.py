from fastapi import FastAPI, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from datetime import datetime
import secrets
from supabase import create_client, Client
import os

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

SUPABASE_URL = "https://qysvkozllkaaqjadnpxn.supabase.co/rest/v1/"
SUPABASE_KEY = "sb_secret_QpzWuFIky4QVOnEr_n43Og_lizDQDM-"

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

def get_user(token: str):
    if not token:
        raise HTTPException(status_code=401, detail="Missing token")
    
    result = supabase.table("users").select("*").eq("token", token).execute()
    if not result.data:
        raise HTTPException(status_code=401, detail="Invalid token")
    return result.data[0]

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

    try:
        result = supabase.table("users").insert({
            "username": name,
            "token": token,
            "invite_code": invite_code
        }).execute()
    except Exception:
        raise HTTPException(status_code=409, detail="This username is already taken")

    return {
        "username": name,
        "token": token,
        "invite_code": invite_code
    }

@app.get("/me")
def me(x_token: str = Header(default=None)):
    user = get_user(x_token)
    partner_name = None

    if user.get("partner_id"):
        partner = supabase.table("users").select("username").eq("id", user["partner_id"]).execute()
        if partner.data:
            partner_name = partner.data[0]["username"]

    return {
        "username": user["username"],
        "invite_code": user["invite_code"],
        "partner": partner_name
    }

class Pairing(BaseModel):
    invite_code: str

@app.post("/pair")
def pair(data: Pairing, x_token: str = Header(default=None)):
    user = get_user(x_token)
    code = data.invite_code.strip().upper()

    other_result = supabase.table("users").select("*").eq("invite_code", code).execute()
    if not other_result.data:
        raise HTTPException(status_code=404, detail="No user with this code")

    other = other_result.data[0]

    if other["id"] == user["id"]:
        raise HTTPException(status_code=400, detail="You can't pair with yourself")
    if user.get("partner_id") or other.get("partner_id"):
        raise HTTPException(status_code=409, detail="One of you is already paired")

    supabase.table("users").update({"partner_id": other["id"]}).eq("id", user["id"]).execute()
    supabase.table("users").update({"partner_id": user["id"]}).eq("id", other["id"]).execute()

    return {"partner": other["username"]}

class NewMessage(BaseModel):
    text: str

@app.get("/messages")
def get_messages(x_token: str = Header(default=None)):
    user = get_user(x_token)
    if not user.get("partner_id"):
        raise HTTPException(status_code=400, detail="Not paired yet")

    result = supabase.table("messages")\
        .select("id, text, created_at, sender_id, users!messages_sender_id_fkey(username)")\
        .or_(f"and(sender_id.eq.{user['id']},receiver_id.eq.{user['partner_id']}),and(sender_id.eq.{user['partner_id']},receiver_id.eq.{user['id']})")\
        .order("id")\
        .execute()

    messages = []
    for r in result.data:
        messages.append({
            "id": r["id"],
            "text": r["text"],
            "author": r["users"]["username"] if r.get("users") else "Unknown",
            "date": r["created_at"],
            "mine": r["sender_id"] == user["id"]
        })
    return messages

@app.post("/messages")
def send_message(msg: NewMessage, x_token: str = Header(default=None)):
    user = get_user(x_token)
    if not user.get("partner_id"):
        raise HTTPException(status_code=400, detail="Not paired yet")

    text = msg.text.strip()
    if not text or len(text) > 1000:
        raise HTTPException(status_code=400, detail="The message must have 1 to 1000 characters")

    supabase.table("messages").insert({
        "sender_id": user["id"],
        "receiver_id": user["partner_id"],
        "text": text,
        "created_at": datetime.now().strftime("%d/%m/%Y %H:%M")
    }).execute()

    return {"ok": True}
