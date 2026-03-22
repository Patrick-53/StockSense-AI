from fastapi import FastAPI, UploadFile, File, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List
import pandas as pd
import io
import json
import logging
from datetime import datetime

from . import models, database, ml_engine, agent, mailer

# Configure Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Database Tables
models.Base.metadata.create_all(bind=database.engine)

app = FastAPI(title="Inventory AI Agent")

# Allow CORS for Frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Allow all for dev
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Dependency
def get_db():
    db = database.SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.get("/")
def read_root():
    return {"message": "Inventory AI Agent API is running"}

@app.post("/api/upload-sales")
async def upload_sales(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """
    Upload CSV with columns: product_sku, date (YYYY-MM-DD), units_sold
    """
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="Only CSV files are allowed.")
    
    try:
        content = await file.read()
        df = pd.read_csv(io.BytesIO(content))
        
        # Simple Validation
        required_cols = {'product_sku', 'date', 'units_sold'}
        if not required_cols.issubset(df.columns):
             raise HTTPException(status_code=400, detail=f"CSV must contain columns: {required_cols}")

        records_count = 0
        for _, row in df.iterrows():
            # Find Product by SKU
            product = db.query(models.Product).filter(models.Product.sku == str(row['product_sku'])).first()
            if not product:
                continue # Skip unknown products or log warning

            # Parse Date
            try:
                sale_date = datetime.strptime(str(row['date']), '%Y-%m-%d').date()
            except ValueError:
                continue

            # Check if record exists to avoid duplicates (simplified)
            exists = db.query(models.SalesHistory).filter(
                models.SalesHistory.product_id == product.id,
                models.SalesHistory.date == sale_date
            ).first()

            if not exists:
                sale_record = models.SalesHistory(
                    product_id=product.id,
                    date=sale_date,
                    units_sold=int(row['units_sold'])
                )
                db.add(sale_record)
                records_count += 1
        
        db.commit()
        return {"message": f"Successfully processed {records_count} sales records."}
        
    except Exception as e:
        logger.error(f"Upload Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/run-predictions")
def run_predictions(db: Session = Depends(get_db)):
    """
    Triggers ML Engine for all products.
    """
    logger.info("--- Starting Prediction Run ---")
    print("--- Starting Prediction Run ---")
    
    products = db.query(models.Product).all()
    results = []
    drafted_count = 0
    
    for product in products:
        print(f"Analyzing Product: {product.sku}...")
        
        # 1. Predict
        try:
            prediction = ml_engine.predict_stockout(product.id, db)
        except Exception as e:
            logger.error(f"ML Engine Failed for {product.sku}: {e}")
            results.append(f"Error analyzing {product.sku}")
            continue
        
        # 2. Check if we need to order
        if prediction and prediction['recommended_reorder_qty'] > 0:
            print(f"   -> STOCKOUT RISK! {product.sku} needs {prediction['recommended_reorder_qty']} units.")
            
            # Check if there is already a PENDING PO for this product to avoid duplicates
            existing_po = db.query(models.PurchaseOrder).filter(
                models.PurchaseOrder.product_id == product.id,
                models.PurchaseOrder.status == models.POStatus.PENDING.value
            ).first()
            
            if not existing_po:
                # 3. Agent Drafts PO
                print(f"   -> Calling Agent to draft PO for {product.sku}...")
                po = agent.draft_purchase_order(product.id, prediction, db)
                if po:
                    drafted_count += 1
                    results.append(f"Drafted PO for {product.sku}")
            else:
                 print(f"   -> Skipped (Pending PO exists)")
                 results.append(f"Skipped {product.sku} (Pending PO exists)")
        else:
             print(f"   -> OK (Healthy Stock)")
             results.append(f"OK {product.sku}")

    print(f"--- Run Complete. Drafted {drafted_count} POs. ---")
    return {"message": f"Analysis complete. {drafted_count} new POs drafted.", "details": results}

@app.get("/api/pending-approvals")
def get_pending_approvals(db: Session = Depends(get_db)):
    """
    Returns all POs waiting for review.
    """
    pos = db.query(models.PurchaseOrder).filter(
        models.PurchaseOrder.status == models.POStatus.PENDING.value
    ).all()
    
    response_data = []
    for po in pos:
        try:
            email_content = json.loads(po.drafted_email_body)
        except:
            email_content = {"email_subject": "Error", "email_body": "Corrupted Data"}

        response_data.append({
            "id": po.id,
            "sku": po.product.sku,
            "product_name": po.product.name,
            "supplier": po.product.supplier.name if po.product.supplier else "Unknown",
            "recommended_qty": po.recommended_qty,
            "total_cost": po.recommended_qty * po.product.unit_cost if po.product.unit_cost else 0,
            "email_subject": email_content.get("email_subject"),
            "email_body": email_content.get("email_body"),
            "created_at": po.created_at
        })
        
    return response_data

@app.get("/api/po-history")
def get_po_history(db: Session = Depends(get_db)):
    """
    Returns all POs that have been sent or fulfilled.
    """
    pos = db.query(models.PurchaseOrder).filter(
        models.PurchaseOrder.status.in_([models.POStatus.SENT.value, models.POStatus.FULFILLED.value])
    ).order_by(models.PurchaseOrder.created_at.desc()).all()
    
    response_data = []
    for po in pos:
        try:
            email_content = json.loads(po.drafted_email_body)
        except:
            email_content = {"email_subject": "Error", "email_body": "Corrupted Data"}

        response_data.append({
            "id": po.id,
            "sku": po.product.sku,
            "product_name": po.product.name,
            "supplier": po.product.supplier.name if po.product.supplier else "Unknown",
            "recommended_qty": po.recommended_qty,
            "total_cost": po.recommended_qty * po.product.unit_cost if po.product.unit_cost else 0,
            "email_subject": email_content.get("email_subject"),
            "email_body": email_content.get("email_body"),
            "created_at": po.created_at,
            "status": po.status
        })
        
    return response_data

@app.post("/api/approve-po/{po_id}")
def approve_po(po_id: int, db: Session = Depends(get_db)):
    """
    Triggers Mailer to send the PO.
    """
    result = mailer.dispatch_approved_po(po_id, db)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result

@app.delete("/api/reject-po/{po_id}")
def reject_po(po_id: int, db: Session = Depends(get_db)):
    """
    Deletes a drafted PO.
    """
    po = db.query(models.PurchaseOrder).filter(models.PurchaseOrder.id == po_id).first()
    if not po:
         raise HTTPException(status_code=404, detail="PO not found")
    
    db.delete(po)
    db.commit()
    return {"message": "PO Rejected and Deleted"}
