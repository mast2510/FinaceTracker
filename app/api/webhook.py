from fastapi import APIRouter, Request, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.services.telegram_handler import handle_update
from app.core.config import settings

router = APIRouter()

@router.post("/telegram")
async def telegram_webhook(request: Request, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    """
    Receives incoming webhook updates from Telegram.
    Verifies the secret token to ensure the request is actually from Telegram.
    """
    secret_token = request.headers.get("X-Telegram-Bot-Api-Secret-Token")
    if secret_token != settings.TELEGRAM_SECRET_TOKEN:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid Secret Token")
        
    update = await request.json()
    background_tasks.add_task(handle_update, update, db)
    return {"status": "ok"}
