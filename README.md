# Family Expense Tracker API

A FastAPI backend that powers a Telegram bot for tracking family expenses in natural language.

Users can:
- send text like “Spent 450 on groceries”
- send receipt images
- get monthly summaries
- ask simple expense-related questions

The system uses an LLM (via Groq/OpenAI-compatible API) to parse text/images into structured expense records and stores them in PostgreSQL.

---

## Features

- Telegram webhook integration
- Natural language expense parsing
- Receipt image parsing (vision model)
- Multi-user/family support (chat-based)
- Monthly summary by category (`/summary`)
- Currency normalization to INR
- Admin-only allow-list controls:
  - `/adduser <telegram_id>`
  - `/removeuser <telegram_id>`
  - `/listusers`

---

## Tech Stack

- **Backend:** FastAPI
- **Database:** PostgreSQL (SQLAlchemy ORM)
- **Migrations:** Alembic
- **HTTP Client:** httpx
- **LLM Parsing:** Groq endpoint via OpenAI SDK
- **Messaging Platform:** Telegram Bot API

---

## Project Structure

```text
app/
  api/
    webhook.py             # Telegram webhook endpoint
  core/
    config.py              # Environment config (Pydantic settings)
  db/
    base.py                # SQLAlchemy Base
    models.py              # ORM models (Family, User, Expense)
    session.py             # Engine/session factory
  services/
    ai_parser.py           # Text + image parsing through LLM
    currency.py            # Currency conversion to INR
    expense.py             # Expense/business logic
    telegram_api.py        # Telegram API calls
    telegram_handler.py    # Main update processing flow
  main.py                  # FastAPI app entrypoint

alembic/
  env.py
  versions/                # DB migrations


  Environment Variables
Create a .env file in the project root:

DATABASE_URL=postgresql://<user>:<password>@<host>:<port>/<db>
TELEGRAM_BOT_TOKEN=your_bot_token
GROQ_API_KEY=your_groq_api_key
TELEGRAM_SECRET_TOKEN=your_random_secret
ADMIN_USER_ID=your_telegram_user_id
WEBHOOK_URL=https://your-public-domain
LLM_MODEL=llama-3.1-8b-instant


Notes
WEBHOOK_URL should be a public HTTPS URL.
Telegram webhook endpoint used by this app: /webhook/telegram.
Setup
Create and activate virtual environment

python3 -m venv .venv
source .venv/bin/activate
Install dependencies

pip install -r requirements.txt
Run database migrations

alembic upgrade head
Start server

uvicorn app.main:app --reload
Server default: http://127.0.0.1:8000

Health/root endpoint:

GET / -> {"message":"Expense Tracker API is running"}
Telegram Webhook
On startup, app tries to set Telegram webhook automatically using:

WEBHOOK_URL
TELEGRAM_SECRET_TOKEN
TELEGRAM_BOT_TOKEN
Incoming webhook requests are verified via:

X-Telegram-Bot-Api-Secret-Token
Bot Commands
/start – Intro/help message
/summary – Month-to-date category summary
/adduser <telegram_id> – Admin only
/removeuser <telegram_id> – Admin only
/listusers – Admin only
Example Inputs
Text expense
Spent 250 on groceries
Paid $20 for lunch at Subway
Yesterday I paid 1200 rent
Receipt image
Send a photo of a receipt (optional caption)
High-Level Flow
User sends message/photo in Telegram
Telegram calls POST /webhook/telegram
Backend verifies secret token
Update is processed in background task
Message/photo is parsed by LLM
Data is normalized (currency -> INR if needed)
Expense is saved in PostgreSQL
Bot sends confirmation response
Development Notes
SQLAlchemy models are initialized at app startup (Base.metadata.create_all) for convenience.
Alembic is included for schema migration management.
Keep secrets out of git (.env should be ignored).
Troubleshooting
401 Invalid Secret Token on webhook
Ensure Telegram webhook secret matches TELEGRAM_SECRET_TOKEN.
Webhook not being called
Confirm WEBHOOK_URL is public HTTPS and reachable.
Verify webhook registration from logs.
LLM parsing errors
Check GROQ_API_KEY and model availability.
Validate API/network connectivity.
Currency conversion fallback used
Exchange-rate API may be unreachable; fallback rates are applied.
License
Add your preferred license here (MIT, Apache-2.0, etc.).


If you want, I can also give you a **shorter one-page README version** (minimal and clean) for portfolio/GitHub presentation.