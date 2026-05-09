import httpx

async def convert_to_inr(amount: float, from_currency: str) -> float:
    """
    Converts a given amount from a specified currency to INR using the free exchangerate-api.
    If from_currency is already INR, returns the original amount.
    """
    from_currency = from_currency.upper().strip()
    if from_currency == "INR":
        return amount
        
    url = f"https://api.exchangerate-api.com/v4/latest/{from_currency}"
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(url, timeout=5.0)
            response.raise_for_status()
            data = response.json()
            
            rate = data.get("rates", {}).get("INR")
            if not rate:
                raise ValueError(f"Could not find INR exchange rate for {from_currency}")
                
            return round(amount * rate, 2)
    except Exception as e:
        print(f"Currency conversion failed: {e}")
        # Fallback to roughly estimated rates if the API is down
        fallback_rates = {"USD": 83.5, "EUR": 90.0, "GBP": 105.0}
        rate = fallback_rates.get(from_currency, 1.0)
        return round(amount * rate, 2)
