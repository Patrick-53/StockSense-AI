from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text, Date, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
from .database import Base

class POStatus(str, enum.Enum):
    PENDING = "Pending Approval"
    SENT = "Sent"
    FULFILLED = "Fulfilled"

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    company_name = Column(String, index=True)
    email = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    suppliers = relationship("Supplier", back_populates="user")
    products = relationship("Product", back_populates="user")


class Supplier(Base):
    __tablename__ = "suppliers"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    name = Column(String, index=True)
    contact_email = Column(String)
    lead_time_days = Column(Integer)

    user = relationship("User", back_populates="suppliers")
    products = relationship("Product", back_populates="supplier")


class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    supplier_id = Column(Integer, ForeignKey("suppliers.id"))
    sku = Column(String, index=True)
    name = Column(String)
    current_stock = Column(Integer)
    unit_cost = Column(Float)
    minimum_order_qty = Column(Integer)

    user = relationship("User", back_populates="products")
    supplier = relationship("Supplier", back_populates="products")
    sales_history = relationship("SalesHistory", back_populates="product")
    purchase_orders = relationship("PurchaseOrder", back_populates="product")


class SalesHistory(Base):
    __tablename__ = "sales_history"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"))
    date = Column(Date)
    units_sold = Column(Integer)

    product = relationship("Product", back_populates="sales_history")


class PurchaseOrder(Base):
    __tablename__ = "purchase_orders"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"))
    status = Column(String, default=POStatus.PENDING.value) # Storing as String for simplicity with the Enum value
    drafted_email_body = Column(Text)
    recommended_qty = Column(Integer)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    product = relationship("Product", back_populates="purchase_orders")
