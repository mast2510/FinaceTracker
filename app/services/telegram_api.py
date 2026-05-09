import httpx
import logging
from app.core.config import settings

logger = logging.getLogger(__name__)

TELEGRAM_API_URL = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}"

async def send_message(chat_id: int | str, text: str):
    """
    Sends a message to a Telegram chat.
    """
    url = f"{TELEGRAM_API_URL}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML"
    }
    
    async with httpx.AsyncClient() as client:
        response = await client.post(url, json=payload)
        response.raise_for_status()
        return response.json()

async def set_webhook():
    """
    Sets the Telegram webhook URL.
    """
    if not settings.WEBHOOK_URL:
        logger.warning("WEBHOOK_URL not set. Skipping webhook setup.")
        return

    url = f"{TELEGRAM_API_URL}/setWebhook"
    webhook_endpoint = f"{settings.WEBHOOK_URL}/webhook/telegram"
    
    async with httpx.AsyncClient() as client:
        try:
            payload = {
                "url": webhook_endpoint,
                "secret_token": settings.TELEGRAM_SECRET_TOKEN
            }
            response = await client.post(url, json=payload)
            response.raise_for_status()
            logger.info("Telegram webhook set successfully.")
            return response.json()
        except Exception as e:
            logger.error(f"Failed to set Telegram webhook: {e}")
            return None

async def download_file(file_id: str) -> bytes | None:
    """
    Gets the file path from Telegram and downloads the file bytes.
    """
    url = f"{TELEGRAM_API_URL}/getFile"
    
    async with httpx.AsyncClient() as client:
        try:
            # 1. Get the file path
            resp = await client.get(url, params={"file_id": file_id})
            resp.raise_for_status()
            data = resp.json()
            
            if not data.get("ok"):
                logger.error(f"Telegram getFile failed: {data}")
                return None
                
            file_path = data["result"]["file_path"]
            
            # 2. Download the file bytes
            download_url = f"https://api.telegram.org/file/bot{settings.TELEGRAM_BOT_TOKEN}/{file_path}"
            img_resp = await client.get(download_url)
            img_resp.raise_for_status()
            
            return img_resp.content
        except Exception as e:
            logger.error(f"Failed to download file from Telegram: {e}")
            return None
