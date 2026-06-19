import os
import re
import json
import logging
from dotenv import load_dotenv
from huggingface_hub import InferenceClient

load_dotenv()

logger = logging.getLogger(__name__)

# Initialize client — may be None if no API key
_api_key = os.getenv("HF_API_KEY")
client = InferenceClient(token=_api_key) if _api_key else None


def analyze_bank_transaction(text):
    """
    Analyze a bank transaction using Mistral-7B.
    Used for detailed analysis of individual transactions.
    """
    if not client:
        logger.warning("HF_API_KEY not set — skipping AI analysis")
        return None

    try:
        response = client.text_generation(
            model="mistralai/Mistral-7B-Instruct-v0.2",
            prompt=f"""
You are a bank statement analyzer for an Indian family.

Transaction text: {text}

Classify into appropriate category based on these common patterns:
- Business Deposit / Dividend / Allowance / Tuition → Income
- Insurance Premium / Home Loan EMI → Loan & Insurance
- Amazon / Online Shopping / Zomato / Swiggy → Shopping & Dining
- Groceries (BigBasket, Reliance) → Groceries
- Fuel (BPCL) → Transportation
- Electricity Bill → Utilities
- Online Games / Movie Tickets / Hobby Supplies → Entertainment
- College Canteen / Bus Pass → Education & Transport
- Gifts / Pharmacy / Medical → Personal & Medical

Return only valid JSON:
{{
  "merchant": "",
  "amount": "",
  "category": "",
  "type": "income or expense"
}}

""",
            max_new_tokens=300
        )
        return response
    except Exception as e:
        logger.error(f"HuggingFace API error: {e}")
        return None


def categorize_with_ai(description: str) -> str | None:
    """
    Categorize a transaction description using HuggingFace AI.
    Returns a category name string, or None if unavailable/failed.

    This is used as a fallback by services/categorizer.py when
    rule-based matching returns 'Other'.
    """
    if not client:
        logger.debug("HuggingFace client not available — skipping AI categorization")
        return None

    try:
        prompt = f"""<s>[INST] You are a financial transaction categorizer.
Categorize the following transaction description into ONE of these categories:
- Food & Dining
- Shopping
- Transportation
- Healthcare
- Entertainment
- Utilities
- Education
- Travel
- Rent
- Salary
- Freelance
- Investment
- Business
- Gift
- Other

Transaction: "{description}"

Respond with ONLY the category name, nothing else. [/INST]"""

        response = client.text_generation(
            model="mistralai/Mistral-7B-Instruct-v0.2",
            prompt=prompt,
            max_new_tokens=30,
            temperature=0.1,
        )

        if response:
            # Clean the response
            result = response.strip().strip('"').strip("'")
            # Remove any extra text after newlines
            result = result.split('\n')[0].strip()
            if result:
                return result

    except Exception as e:
        logger.warning(f"HuggingFace AI categorization failed: {e}")

    return None


def categorize_batch_ai(descriptions: list[str]) -> list[str | None]:
    """
    Categorize multiple transaction descriptions using AI.
    Returns a list of category names.
    """
    if not client:
        return [None] * len(descriptions)

    results = []
    for desc in descriptions:
        results.append(categorize_with_ai(desc))
    return results
