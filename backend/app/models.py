from sqlalchemy import Column, Integer, String, Float, Date, DateTime, ForeignKey
from sqlalchemy.sql import func
from .database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    full_name = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class SalesRecord(Base):
    """
    Populated via the /uploads endpoint, which parses an uploaded CSV
    and inserts one row per line. Kept intentionally simple (region/
    product/amount/date) since the point of this demo is the platform
    around it — pipeline, auth, deployment — not a complex sales schema.
    """
    __tablename__ = "sales_records"

    id = Column(Integer, primary_key=True, index=True)
    region = Column(String, index=True, nullable=False)
    product = Column(String, index=True, nullable=False)
    amount = Column(Float, nullable=False)
    sale_date = Column(Date, nullable=False)
    uploaded_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Booking(Base):
    __tablename__ = "bookings"

    id = Column(Integer, primary_key=True, index=True)
    resource_name = Column(String, nullable=False)
    booked_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    start_time = Column(DateTime(timezone=True), nullable=False)
    end_time = Column(DateTime(timezone=True), nullable=False)
    notes = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
