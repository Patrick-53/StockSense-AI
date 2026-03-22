import os
import json
import logging
import traceback
from datetime import date
from sqlalchemy.orm import Session
from .models import Product, Supplier, PurchaseOrder, POStatus

# Configure Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Try to configure Gemini; handle missing key gracefully
HAS_LLM = False
try:
    import google.generativeai as genai
    GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
    # Check if key is the default placeholder or empty
    if GOOGLE_API_KEY and not GOOGLE_API_KEY.startswith("your_gemini"):
        genai.configure(api_key=GOOGLE_API_KEY)
        HAS_LLM = True
        logger.info("Gemini AI initialized successfully.")
    else:
        logger.warning("GOOGLE_API_KEY missing or invalid. Using Mock Agent.")
        HAS_LLM = False
except ImportError:
    logger.warning("google-generativeai package not installed. Using Mock Agent.")
    HAS_LLM = False

def draft_purchase_order(product_id: int, prediction_data: dict, db: Session):
    """
    Orchestrates the creation of a Purchase Order draft.
    """
    logger.info(f"Starting PO draft for Product ID {product_id}...")
    
    # 1. Fetch Context
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        logger.error(f"Product {product_id} not found.")
        return None
    
    supplier = product.supplier
    if not supplier:
        logger.error(f"Supplier for product {product_id} not found.")
        return None

    # Prepare data for the prompt
    context = {
        "supplier_name": supplier.name,
        "contact_email": supplier.contact_email,
        "product_name": product.name,
        "sku": product.sku,
        "current_stock": product.current_stock,
        "lead_time_days": supplier.lead_time_days,
        "predicted_stockout_date": str(prediction_data.get("predicted_stockout_date")),
        "recommended_qty": prediction_data.get("recommended_reorder_qty"),
        "my_company_name": product.user.company_name if product.user else "My Company",
        "my_name": "Procurement Manager"
    }

    # 2. Generate Content
    logger.info(f"Generating content for {product.sku} (LLM Active: {HAS_LLM})...")
    
    if HAS_LLM:
        try:
            llm_output = generate_po_content_llm(context)
        except Exception as e:
            logger.error(f"LLM Generation CRASHED: {e}")
            traceback.print_exc()
            llm_output = generate_po_content_mock(context)
    else:
        llm_output = generate_po_content_mock(context)

    # 3. Save to Database
    try:
        new_po = PurchaseOrder(
            product_id=product.id,
            status=POStatus.PENDING.value,
            drafted_email_body=json.dumps(llm_output),
            recommended_qty=context["recommended_qty"]
        )
        
        db.add(new_po)
        db.commit()
        db.refresh(new_po)
        
        logger.info(f"Successfully Drafted PO #{new_po.id} for {product.sku}")
        return new_po
    except Exception as e:
        logger.error(f"Database Save Error: {e}")
        db.rollback()
        return None

def generate_po_content_llm(context: dict) -> dict:
    """
    Calls Gemini Pro to draft the email.
    """
    print(f"   >>> Calling Gemini API for {context['sku']}...")
    model = genai.GenerativeModel('gemini-pro')
    
    prompt = f"""
    You are an AI Procurement Agent for {context['my_company_name']}.
    Draft a professional purchase order email to our supplier "{context['supplier_name']}".
    
    **Context:**
    - Product: {context['product_name']} (SKU: {context['sku']})
    - Current Stock: {context['current_stock']}
    - We are predicted to run out of stock by: {context['predicted_stockout_date']}
    - Supplier Lead Time: {context['lead_time_days']} days
    - Order Quantity Required: {context['recommended_qty']} units
    
    **Goal:**
    Request a purchase order for the required quantity. Be polite but direct.
    
    **Format:**
    You must output strictly VALID JSON with no markdown formatting.
    {{
        "email_subject": "string",
        "email_body": "string (formatted with \\n for newlines)",
        "po_line_items": [
            {{ "sku": "{context['sku']}", "qty": {context['recommended_qty']}, "description": "{context['product_name']}" }}
        ]
    }}
    """
    
    try:
        response = model.generate_content(prompt)
        text = response.text.replace("```json", "").replace("```", "").strip()
        print(f"   >>> Gemini Response Received (Length: {len(text)})")
        return json.loads(text)
    except Exception as e:
        print(f"   >>> Gemini Error: {e}")
        logger.error(f"LLM Generation failed: {e}")
        return generate_po_content_mock(context)

def generate_po_content_mock(context: dict) -> dict:
    """
    Fallback deterministic generator.
    """
    print(f"   >>> Using Mock Generator for {context['sku']}...")
    subject = f"Purchase Order: {context['product_name']} (SKU: {context['sku']})"
    body = f"""Dear {context['supplier_name']},

Please accept this order for the following items:

Product: {context['product_name']}
SKU: {context['sku']}
Quantity: {context['recommended_qty']}

We need these delivered within your standard lead time of {context['lead_time_days']} days.

Best regards,
{context['my_name']}
{context['my_company_name']}
"""
    return {
        "email_subject": subject,
        "email_body": body,
        "po_line_items": [
            { "sku": context['sku'], "qty": context['recommended_qty'], "description": context['product_name'] }
        ]
    }
