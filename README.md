# Bissa Messages

A private, sweet messaging app for couples.  
Two people can create accounts, connect with an invite code, and exchange messages in a private shared chat.

## Features

- Simple username registration
- Recovery key (token) to sign back in
- Pairing system via short invite codes
- Private chat only visible to the paired couple
- Clean and mobile-friendly interface

## Tech Stack

- **Frontend**: HTML + CSS + Vanilla JavaScript
- **Backend**: FastAPI (Python)
- **Database**: Supabase (PostgreSQL)
- **Hosting**:
  - Frontend → Netlify
  - Backend → Render

## How it works

1. Each person registers with a username
2. They receive a personal invite code and a recovery key
3. One person shares their invite code with the other
4. After pairing, they can send messages to each other
5. Messages are private and only visible to the couple

## Local Development

1. Clone the repository
2. Create a virtual environment and install dependencies:

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
