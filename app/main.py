from fastapi import FastAPI
from contextlib import asynccontextmanager
import logging

from app.api.webhook import router as webhook_router
from app.services.telegram_api import set_webhook
from app.db.base import Base
from app.db.session import engine
import app.db.models  # Import models to ensure they are registered with Base

# Configure basic logging for the application
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Create tables if they don't exist (useful for initial deployment without manual alembic)
    Base.metadata.create_all(bind=engine)
    # Startup: Set telegram webhook
    await set_webhook()
    yield
    # Shutdown logic can go here

app = FastAPI(title="Family Expense Tracker API", lifespan=lifespan)

app.include_router(webhook_router, prefix="/webhook", tags=["Webhook"])

@app.get("/")
def read_root():
    return {"message": "Expense Tracker API is running"}
