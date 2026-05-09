import json
from datetime import datetime
from pydantic import BaseModel, Field
from openai import AsyncOpenAI
from app.core.config import settings

client = AsyncOpenAI(
    base_url="https://api.groq.com/openai/v1",
    api_key=settings.GROQ_API_KEY,
)

class ParsedExpense(BaseModel):
    amount: float = Field(description="The monetary amount of the expense. If not mentioned, return 0.0")
    currency: str = Field(description="The exact currency specified by the user (e.g. USD, EUR, GBP). Default is INR if not specified.", default="INR")
    category: str = Field(description="A short category for the expense (e.g., Groceries, Dining, Transport, Utilities, Entertainment, Health, Shopping, Other)")
    sub_category: str | None = Field(description="A more specific sub-category (e.g. fruits, spices, vegetables).", default=None)
    merchant: str | None = Field(description="The name of the store, merchant, or person paid. If not mentioned, return null.", default=None)
    location: str | None = Field(description="The physical location or city of the expense.", default=None)
    payment_mode: str | None = Field(description="How the expense was paid (e.g. cash, credit card, upi).", default=None)
    description: str | None = Field(description="A brief description of the expense. If not mentioned, return null.", default=None)
    notes: str | None = Field(description="Any additional info or tags provided by the user.", default=None)
    date: str = Field(description="The date of the expense in YYYY-MM-DD format. Default to today if not specified.")

class ParsedResponse(BaseModel):
    is_expense: bool = Field(description="True if the user is logging an expense. False if asking a general question.")
    answer: str | None = Field(description="The answer to the user's question, if is_expense is False.", default=None)
    expense_data: ParsedExpense | None = Field(description="The extracted expense data, if is_expense is True.", default=None)

async def parse_expense_from_text(text: str, context: str = "") -> ParsedResponse:
    """
    Uses an LLM via Groq to parse a natural language string into a structured ParsedResponse.
    """
    today_str = datetime.utcnow().strftime("%Y-%m-%d")
    system_prompt = f"""
    You are an intelligent expense parsing and answering assistant. 
    Today's date is {today_str}.
    Your job is to determine if the user is logging an expense or asking a question.
    - If they are logging an expense, set "is_expense" to true and extract the details into "expense_data".
    - If they are asking a question or just saying hi, set "is_expense" to false and provide a helpful answer in "answer".
    
    Extract the exact monetary amount and the exact currency specified by the user (e.g., USD, EUR). If no currency is explicitly mentioned, default to INR. DO NOT attempt to convert the currency yourself.
    
    If they are asking a question about their past expenses, use the following database context to answer accurately:
    --- DATABASE CONTEXT (Recent Expenses) ---
    {context if context else 'No recent expenses found.'}
    ------------------------------------------
    
    You MUST respond with a valid JSON object matching this schema:
    {{
        "is_expense": boolean,
        "answer": string or null,
        "expense_data": {{
            "amount": float,
            "currency": string,
            "category": string,
            "sub_category": string or null,
            "merchant": string or null,
            "location": string or null,
            "payment_mode": string or null,
            "description": string or null,
            "notes": string or null,
            "date": string (YYYY-MM-DD)
        }} or null
    }}
    Do not include markdown blocks or any other text, just the raw JSON object.
    """
    
    response = await client.chat.completions.create(
        model=settings.LLM_MODEL,
        messages=[
            {"role": "user", "content": f"{system_prompt}\n\nHere is the user's message to parse:\n{text}"}
        ],
        response_format={ "type": "json_object" } # Using JSON mode
    )
    
    try:
        content = response.choices[0].message.content
        data = json.loads(content)
        return ParsedResponse(**data)
    except Exception as e:
        # Fallback or logging could be added here
        raise ValueError(f"Failed to parse LLM response: {e}")

async def parse_expense_from_image(base64_image: str, text: str = "", context: str = "") -> ParsedResponse:
    """
    Uses Llama-4-Scout (Vision) to parse a receipt image into a structured ParsedResponse.
    """
    today_str = datetime.utcnow().strftime("%Y-%m-%d")
    system_prompt = f"""
    You are an intelligent expense parsing and answering assistant with vision capabilities. 
    Today's date is {today_str}.
    Your job is to read the uploaded receipt image (and any attached text) to determine if the user is logging an expense.
    - Set "is_expense" to true and extract the details from the receipt into "expense_data".
    - If the image is NOT a receipt, set "is_expense" to false and explain in "answer".
    
    Extract the exact monetary amount and the exact currency specified on the receipt (e.g., USD, EUR). If no currency is explicitly mentioned, default to INR. DO NOT attempt to convert the currency yourself.
    
    If there is any database context provided, use it to answer questions if needed:
    --- DATABASE CONTEXT (Recent Expenses) ---
    {context if context else 'No recent expenses found.'}
    ------------------------------------------
    
    You MUST respond with a valid JSON object matching this schema:
    {{
        "is_expense": boolean,
        "answer": string or null,
        "expense_data": {{
            "amount": float,
            "currency": string,
            "category": string,
            "sub_category": string or null,
            "merchant": string or null,
            "location": string or null,
            "payment_mode": string or null,
            "description": string or null,
            "notes": string or null,
            "date": string (YYYY-MM-DD)
        }} or null
    }}
    Do not include markdown blocks or any other text, just the raw JSON object.
    """
    
    user_content = [
        {"type": "text", "text": f"{system_prompt}\n\nHere is the user's text caption:\n{text}"},
        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}}
    ]
    
    response = await client.chat.completions.create(
        model="meta-llama/llama-4-scout-17b-16e-instruct",
        messages=[
            {"role": "user", "content": user_content}
        ],
        response_format={ "type": "json_object" } # Using JSON mode
    )
    
    try:
        content = response.choices[0].message.content
        data = json.loads(content)
        return ParsedResponse(**data)
    except Exception as e:
        raise ValueError(f"Failed to parse Vision LLM response: {e}")
