from .database import SessionLocal, engine
from .models import Base, User, Supplier, Product, SalesHistory
from datetime import date, timedelta
import random

def seed_data():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    # Check if data exists
    if db.query(User).first():
        print("Data already exists. Skipping seed.")
        db.close()
        return

    print("Seeding data...")

    # 1. Create User
    user = User(
        company_name="TechFlow Inc.",
        email="admin@techflow.io",
        hashed_password="hashed_secret_password" # In real app, hash this!
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    # 2. Create Suppliers
    supplier_a = Supplier(user_id=user.id, name="Global Chips Ltd", contact_email="orders@globalchips.test", lead_time_days=14)
    supplier_b = Supplier(user_id=user.id, name="FastPack Packaging", contact_email="sales@fastpack.test", lead_time_days=3)
    
    db.add_all([supplier_a, supplier_b])
    db.commit()

    # 3. Create Products
    product_cpu = Product(
        user_id=user.id,
        supplier_id=supplier_a.id,
        sku="CPU-X99",
        name="High-Perf Processor X99",
        current_stock=120,
        unit_cost=150.00,
        minimum_order_qty=50
    )
    
    product_box = Product(
        user_id=user.id,
        supplier_id=supplier_b.id,
        sku="BOX-MED",
        name="Medium Shipping Box",
        current_stock=5000, # Lots of stock, shouldn't trigger reorder
        unit_cost=0.50,
        minimum_order_qty=200
    )

    db.add_all([product_cpu, product_box])
    db.commit()

    # 4. Create Sales History (The "Brain" needs this)
    # CPU-X99: Sells about 10 units/day. 
    # Current stock 120 / 10 = 12 days left. 
    # Lead time 14 days. 
    # PREDICTION: Stockout in 12 days. Lead time is 14. 
    # RESULT: Should trigger a PO immediately because we are already inside the danger zone (12 < 14).

    sales_records = []
    today = date.today()
    
    # Generate 60 days of sales history
    for i in range(60):
        d = today - timedelta(days=i+1) # Past dates
        
        # CPU Sales (High volume)
        sales_records.append(SalesHistory(product_id=product_cpu.id, date=d, units_sold=random.randint(8, 12)))
        
        # Box Sales (Steady)
        sales_records.append(SalesHistory(product_id=product_box.id, date=d, units_sold=random.randint(40, 60)))

    db.add_all(sales_records)
    db.commit()

    print("Seeding complete!")
    print(f"Created User: {user.email}")
    print(f"Created {len(sales_records)} sales records.")
    
    db.close()

if __name__ == "__main__":
    seed_data()
