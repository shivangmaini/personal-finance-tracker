"""
services/florence_ai.py — Florence-2 OCR (NOT used in the live upload pipeline)
---------------------------------------------------------------------------------
Kept for a future "scanned document OCR" feature (Path C scope), but
INTENTIONALLY DISCONNECTED from routes/upload.py for now.

WHY: This file used to load the model at MODULE level —
    processor = AutoProcessor.from_pretrained(...)
    model     = AutoModelForCausalLM.from_pretrained(...)
That meant simply writing `from services.florence_ai import analyze_receipt`
anywhere in the codebase triggered a synchronous ~460M-parameter model
download + CPU load, even if analyze_receipt() was never called. That's
what hung the laptop for 5 minutes during a routine PDF upload test.

FIX: Model loading is now LAZY — wrapped in _get_model(), which only runs
on the first actual call to analyze_receipt(), and caches the result so
it only loads once per process. Importing this file now does nothing heavy.

Current upload pipeline (routes/upload.py) does NOT call analyze_receipt()
at all — text-based PDF parsing via pdfplumber + financial_parser.py is
the only path in the current scope. This file is parked for later.
"""
from PIL import Image
import torch
import os
from pdf2image import convert_from_path
import re

model_name = "microsoft/Florence-2-base"

# Lazy-loaded singletons — populated on first analyze_receipt() call only.
_processor = None
_model = None


def _get_model():
    """Load Florence-2 on first use only. Never runs on simple import."""
    global _processor, _model
    if _model is None:
        from transformers import AutoProcessor, AutoModelForCausalLM
        _processor = AutoProcessor.from_pretrained(model_name, trust_remote_code=True)
        _model = AutoModelForCausalLM.from_pretrained(
            model_name, trust_remote_code=True, torch_dtype=torch.float32
        )
    return _processor, _model


def analyze_receipt(file_path):
    processor, model = _get_model()
    results = []

    if file_path.lower().endswith(".pdf"):
        pages = convert_from_path(file_path)
    else:
        pages = [Image.open(file_path)]

    for page in pages:
        page = page.convert("RGB")
        inputs = processor(text="<OCR>", images=page, return_tensors="pt")
        generated_ids = model.generate(
            input_ids=inputs["input_ids"],
            pixel_values=inputs["pixel_values"],
            max_new_tokens=1024
        )
        output = processor.batch_decode(generated_ids, skip_special_tokens=True)[0]
        results.append(extract_bank_transactions(output))

    return results


def extract_bank_transactions(text):
    """Extracts structured data from bank statement OCR text"""
    data = {
        "account_holder": None,
        "statement_period": None,
        "opening_balance": None,
        "closing_balance": None,
        "transactions": [],
    }

    holder = re.search(r"Account Holder:\s*(.+?)(?:\n|$)", text)
    if holder:
        data["account_holder"] = holder.group(1).strip()

    period = re.search(r"Statement Period:\s*([\d-]+\s+to\s+[\d-]+)", text)
    if period:
        data["statement_period"] = period.group(1)

    opening = re.search(r"Opening Balance:\s*₹?([\d,]+)", text, re.IGNORECASE)
    if opening:
        data["opening_balance"] = opening.group(1).replace(",", "")

    closing = re.search(r"Closing Balance:\s*₹?([\d,]+)", text, re.IGNORECASE)
    if closing:
        data["closing_balance"] = closing.group(1).replace(",", "")

    txn_pattern = r"(\d{2}-\d{2}-\d{4})\s+(.+?)\s+(TXN|REF)[A-Z0-9]+\s+([\d,]+\.?\d*)"
    for match in re.finditer(txn_pattern, text):
        date = match.group(1)
        description = match.group(2).strip()
        amount = float(match.group(4).replace(",", ""))
        category = categorize_transaction(description)
        txn_type = "income" if any(w in description.lower() for w in [
            "business deposit", "dividend", "allowance", "tuition",
            "part time", "husband allowance", "pocket money"
        ]) else "expense"
        data["transactions"].append({
            "date": date, "description": description,
            "amount": amount, "category": category, "type": txn_type,
        })

    return data


def categorize_transaction(desc):
    desc_lower = desc.lower()
    if any(w in desc_lower for w in [
        "business deposit", "dividend", "allowance", "tuition",
        "part time", "husband allowance", "pocket money"
    ]):
        return "Income"
    elif any(w in desc_lower for w in ["insurance", "emi", "home loan"]):
        return "Loan & Insurance"
    elif any(w in desc_lower for w in ["amazon", "shopping", "zomato", "swiggy"]):
        return "Shopping & Dining"
    elif any(w in desc_lower for w in ["groceries", "bigbasket", "reliance"]):
        return "Groceries"
    elif any(w in desc_lower for w in ["fuel", "bpcl"]):
        return "Fuel"
    elif any(w in desc_lower for w in ["electricity", "bill"]):
        return "Utilities"
    elif any(w in desc_lower for w in ["games", "hobby", "movie"]):
        return "Entertainment"
    elif any(w in desc_lower for w in ["college", "canteen", "bus", "school fees"]):
        return "Education & Transport"
    elif "gift" in desc_lower:
        return "Gifts"
    elif any(w in desc_lower for w in ["pharmacy", "medical", "apollo"]):
        return "Medical"
    else:
        return "Other"


def process_all_statements():
    base_path = os.path.dirname(os.path.dirname(__file__))
    upload_path = os.path.join(base_path, "uploads")
    files = ["Father_Bank_Statement.pdf", "Mother_Bank_Statement.pdf", "Son_Bank_Statement.pdf"]
    all_results = {}
    for file in files:
        pdf_path = os.path.join(upload_path, file)
        print("Processing:", pdf_path)
        all_results[file] = analyze_receipt(pdf_path)
    return all_results
