from sqlalchemy.orm import Session
from sqlalchemy import func
from app.db.models import Family, User, Expense, AllowedUser
from app.services.ai_parser import ParsedExpense
from datetime import datetime

def get_or_create_family(db: Session, chat_id: str) -> Family:
    family = db.query(Family).filter(Family.telegram_chat_id == str(chat_id)).first()
    if not family:
        family = Family(telegram_chat_id=str(chat_id))
        db.add(family)
        db.commit()
        db.refresh(family)
    return family

def get_or_create_user(db: Session, user_id: str, family_id: int, username: str = None, first_name: str = None) -> User:
    user = db.query(User).filter(User.telegram_user_id == str(user_id)).first()
    if not user:
        user = User(
            telegram_user_id=str(user_id),
            username=username,
            first_name=first_name,
            family_id=family_id
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    else:
        # Update details if changed
        if user.username != username or user.first_name != first_name or user.family_id != family_id:
            user.username = username
            user.first_name = first_name
            user.family_id = family_id
            db.commit()
    return user

def add_expense(db: Session, parsed_expense: ParsedExpense, user: User, family: Family) -> Expense:
    # Try parsing date, else fallback to today
    try:
        expense_date = datetime.strptime(parsed_expense.date, "%Y-%m-%d")
    except ValueError:
        expense_date = datetime.utcnow()

    expense = Expense(
        amount=parsed_expense.amount,
        currency=parsed_expense.currency,
        category=parsed_expense.category,
        sub_category=parsed_expense.sub_category,
        merchant=parsed_expense.merchant,
        location=parsed_expense.location,
        payment_mode=parsed_expense.payment_mode,
        description=parsed_expense.description,
        notes=parsed_expense.notes,
        date=expense_date,
        user_id=user.id,
        family_id=family.id
    )
    db.add(expense)
    db.commit()
    db.refresh(expense)
    return expense

def get_family_summary(db: Session, family_id: int) -> dict:
    """
    Returns a summary of expenses by category for the current month.
    """
    now = datetime.utcnow()
    start_of_month = datetime(now.year, now.month, 1)
    
    results = db.query(
        Expense.category,
        func.sum(Expense.amount).label("total")
    ).filter(
        Expense.family_id == family_id,
        Expense.date >= start_of_month
    ).group_by(Expense.category).all()
    
    summary = {row.category: row.total for row in results}
    total = sum(summary.values())
    
    return {"categories": summary, "total": total}

def get_recent_expenses_context(db: Session, family_id: int, limit: int = 50) -> str:
    """
    Fetches the recent expenses for a family and formats them as a readable string
    to be injected into the LLM prompt as context.
    """
    expenses = db.query(Expense).filter(Expense.family_id == family_id).order_by(Expense.date.desc()).limit(limit).all()
    
    if not expenses:
        return "No recent expenses found."
        
    context_lines = []
    for exp in expenses:
        date_str = exp.date.strftime("%Y-%m-%d")
        details = f"[{date_str}] Amount: ₹{exp.amount:.2f} {exp.currency}, Category: {exp.category}"
        if exp.sub_category: details += f", Sub-category: {exp.sub_category}"
        if exp.merchant: details += f", Merchant: {exp.merchant}"
        if exp.location: details += f", Location: {exp.location}"
        if exp.payment_mode: details += f", Paid via: {exp.payment_mode}"
        if exp.description: details += f", Desc: {exp.description}"
        context_lines.append(details)
        
    return "\n".join(context_lines)

def is_user_allowed(db: Session, telegram_user_id: str) -> bool:
    user = db.query(AllowedUser).filter(AllowedUser.telegram_user_id == str(telegram_user_id)).first()
    return user is not None

def add_allowed_user(db: Session, telegram_user_id: str, added_by: str) -> bool:
    if is_user_allowed(db, telegram_user_id):
        return False
    new_user = AllowedUser(telegram_user_id=str(telegram_user_id), added_by=added_by)
    db.add(new_user)
    db.commit()
    return True

def remove_allowed_user(db: Session, telegram_user_id: str) -> bool:
    user = db.query(AllowedUser).filter(AllowedUser.telegram_user_id == str(telegram_user_id)).first()
    if user:
        db.delete(user)
        db.commit()
        return True
    return False

def get_all_allowed_users(db: Session) -> list[str]:
    users = db.query(AllowedUser).all()
    return [u.telegram_user_id for u in users]
