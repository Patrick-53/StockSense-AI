import os
import logging
import json
from sqlalchemy.orm import Session
from .models import PurchaseOrder, POStatus

# Configure Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Try to configure Resend; handle missing key/package
try:
    import resend
    RESEND_API_KEY = os.getenv("RESEND_API_KEY")
    if RESEND_API_KEY:
        resend.api_key = RESEND_API_KEY
        HAS_MAILER = True
    else:
        logger.warning("RESEND_API_KEY not found. Mailer will mock sending.")
        HAS_MAILER = False
except ImportError:
    logger.warning("resend package not installed. Mailer will mock sending.")
    HAS_MAILER = False

SENDER_EMAIL = os.getenv("SENDER_EMAIL", "onboarding@resend.dev") # Default Resend test email

def dispatch_approved_po(po_id: int, db: Session):
    """
    Sends the approved PO email and updates status to 'Sent'.
    """
    po = db.query(PurchaseOrder).filter(PurchaseOrder.id == po_id).first()
    
    if not po:
        return {"error": "Purchase Order not found"}
    
    if po.status != POStatus.PENDING.value:
        return {"error": f"PO is in status '{po.status}', cannot send."}

    # Parse the drafted email content
    try:
        email_content = json.loads(po.drafted_email_body)
        subject = email_content.get("email_subject", f"Purchase Order #{po.id}")
        body = email_content.get("email_body", "Please find the attached PO.")
    except json.JSONDecodeError:
        logger.error(f"Failed to parse PO body for PO #{po.id}")
        return {"error": "Corrupted email draft content"}

    # Get Supplier Email
    supplier = po.product.supplier
    to_email = supplier.contact_email
    
    if not to_email:
         return {"error": "Supplier has no contact email"}

    # Send Email
    if HAS_MAILER:
        try:
            r = resend.Emails.send({
                "from": SENDER_EMAIL,
                "to": to_email,
                "subject": subject,
                "html": body.replace("\n", "<br>") # Simple text-to-html conversion
            })
            logger.info(f"Email sent via Resend: {r}")
        except Exception as e:
            logger.error(f"Resend API Error: {e}")
            return {"error": f"Failed to send email: {str(e)}"}
    else:
        logger.info(f"PROJECT MOCK SEND: To: {to_email} | Subject: {subject}")

    # Update Status
    po.status = POStatus.SENT.value
    db.commit()
    db.refresh(po)
    
    return {"message": "Purchase Order sent successfully", "po_id": po.id, "status": po.status}
