from sqlalchemy.orm import Session
import base64
from app.services.telegram_api import send_message, download_file
from app.services.ai_parser import parse_expense_from_text, parse_expense_from_image
from app.services.expense import (
    get_or_create_family, get_or_create_user, add_expense, get_family_summary, 
    get_recent_expenses_context, is_user_allowed, add_allowed_user, remove_allowed_user, get_all_allowed_users
)
from app.services.currency import convert_to_inr
from app.core.config import settings

async def handle_update(update: dict, db: Session):
    """
    Main entry point for processing an incoming Telegram update.
    """
    if "message" not in update:
        return
    
    message = update["message"]
    chat_id = message["chat"]["id"]
    user_id = message["from"]["id"]
    username = message["from"].get("username")
    first_name = message["from"].get("first_name")
    text = message.get("text", "").strip()
    caption = message.get("caption", "").strip()
    
    photo_data = message.get("photo")
    base64_image = None
    
    if photo_data:
        # Telegram sends an array of photos. The last one is the highest resolution.
        largest_photo = photo_data[-1]
        file_id = largest_photo["file_id"]
        
        await send_message(chat_id, "Processing receipt image...")
        
        img_bytes = await download_file(file_id)
        if img_bytes:
            base64_image = base64.b64encode(img_bytes).decode('utf-8')
        
        text = caption # Use caption as the text if it's a photo

    if not text and not base64_image:
        return

    is_admin = str(user_id) == settings.ADMIN_USER_ID

    # Security Gatekeeper
    if not is_admin and not is_user_allowed(db, str(user_id)):
        await send_message(chat_id, "🚫 You are not authorized to use this bot. Please contact the Admin to be added.")
        return

    # Ensure family (chat) and user exist
    family = get_or_create_family(db, chat_id)
    user = get_or_create_user(db, user_id, family.id, username, first_name)

    # Handle commands
    if text.startswith("/start"):
        await send_message(chat_id, "Welcome to the Family Expense Tracker! Simply send natural language messages like 'I spent $20 on groceries' to track expenses. Use /summary to see this month's spending.")
        return
    
    if text.startswith("/summary"):
        summary_data = get_family_summary(db, family.id)
        if summary_data["total"] == 0:
            await send_message(chat_id, "No expenses logged for this month yet.")
        else:
            msg = f"<b>Month to Date Summary:</b>\n"
            for category, total in summary_data["categories"].items():
                msg += f"- {category}: ₹{total:.2f}\n"
            msg += f"\n<b>Total: ₹{summary_data['total']:.2f}</b>"
            await send_message(chat_id, msg)
        return

    # Admin Commands
    if text.startswith("/adduser"):
        if not is_admin:
            await send_message(chat_id, "🚫 Only the Admin can use this command.")
            return
        parts = text.split()
        if len(parts) < 2:
            await send_message(chat_id, "Usage: /adduser <telegram_id>")
            return
        target_id = parts[1]
        success = add_allowed_user(db, target_id, str(user_id))
        if success:
            await send_message(chat_id, f"✅ User {target_id} has been added to the allowed list.")
        else:
            await send_message(chat_id, f"⚠️ User {target_id} is already in the allowed list.")
        return

    if text.startswith("/removeuser"):
        if not is_admin:
            await send_message(chat_id, "🚫 Only the Admin can use this command.")
            return
        parts = text.split()
        if len(parts) < 2:
            await send_message(chat_id, "Usage: /removeuser <telegram_id>")
            return
        target_id = parts[1]
        success = remove_allowed_user(db, target_id)
        if success:
            await send_message(chat_id, f"✅ User {target_id} has been removed from the allowed list.")
        else:
            await send_message(chat_id, f"⚠️ User {target_id} was not found in the allowed list.")
        return

    if text.startswith("/listusers"):
        if not is_admin:
            await send_message(chat_id, "🚫 Only the Admin can use this command.")
            return
        users = get_all_allowed_users(db)
        if not users:
            await send_message(chat_id, "No users currently in the allowed list.")
        else:
            msg = "<b>Allowed Users:</b>\n" + "\n".join([f"- {u}" for u in users])
            await send_message(chat_id, msg)
        return

    # Process as a natural language expense
    try:
        # Acknowledging message parsing
        # await send_message(chat_id, "Processing expense...")
        # Fetch database context to allow AI to answer questions about past expenses
        db_context = get_recent_expenses_context(db, family.id, limit=50)
        
        if base64_image:
            parsed_data = await parse_expense_from_image(base64_image, text, context=db_context)
        else:
            parsed_data = await parse_expense_from_text(text, context=db_context)
        
        if parsed_data.is_expense and parsed_data.expense_data:
            # Check for currency conversion
            orig_amount = parsed_data.expense_data.amount
            orig_currency = parsed_data.expense_data.currency.upper()
            
            conversion_note = ""
            if orig_currency != "INR":
                converted_amount = await convert_to_inr(orig_amount, orig_currency)
                parsed_data.expense_data.amount = converted_amount
                parsed_data.expense_data.currency = "INR"
                conversion_note = f"\n<i>(Converted from {orig_amount} {orig_currency})</i>"
                
            # Save to DB
            expense = add_expense(db, parsed_data.expense_data, user, family)
            
            # Confirm to user
            confirmation = (
                f"✅ <b>Expense Added</b>\n"
                f"Amount: ₹{expense.amount:.2f}{conversion_note}\n"
                f"Category: {expense.category}\n"
                f"Sub-category: {expense.sub_category or 'N/A'}\n"
                f"Payment Mode: {expense.payment_mode or 'N/A'}\n"
                f"Location: {expense.location or 'N/A'}\n"
                f"Merchant: {expense.merchant or 'N/A'}\n"
                f"Description: {expense.description or 'N/A'}\n"
                f"Notes: {expense.notes or 'N/A'}"
            )
            await send_message(chat_id, confirmation)
        else:
            # It's a general question
            await send_message(chat_id, parsed_data.answer or "I couldn't process your request.")

    except ValueError as e:
        await send_message(chat_id, f"Sorry, I couldn't understand that expense. {str(e)}")
    except Exception as e:
        await send_message(chat_id, f"An error occurred: {str(e)}")
