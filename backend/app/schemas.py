from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, EmailStr


class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: Optional[str] = None


class UserOut(BaseModel):
    id: int
    email: EmailStr
    full_name: Optional[str] = None

    class Config:
        orm_mode = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class SalesRecordOut(BaseModel):
    id: int
    region: str
    product: str
    amount: float
    sale_date: date

    class Config:
        orm_mode = True


class SalesSummary(BaseModel):
    region: str
    total_amount: float
    record_count: int


class BookingCreate(BaseModel):
    resource_name: str
    start_time: datetime
    end_time: datetime
    notes: Optional[str] = None


class BookingOut(BookingCreate):
    id: int
    booked_by: int

    class Config:
        orm_mode = True
