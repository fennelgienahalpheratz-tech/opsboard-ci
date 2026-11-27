from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..auth import get_current_user

router = APIRouter(prefix="/bookings", tags=["bookings"])


@router.post("/", response_model=schemas.BookingOut, status_code=201)
def create_booking(
    booking: schemas.BookingCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    if booking.end_time <= booking.start_time:
        raise HTTPException(status_code=400, detail="end_time must be after start_time")

    # Prevent double-booking the same resource for an overlapping window.
    overlap = (
        db.query(models.Booking)
        .filter(
            models.Booking.resource_name == booking.resource_name,
            models.Booking.start_time < booking.end_time,
            models.Booking.end_time > booking.start_time,
        )
        .first()
    )
    if overlap:
        raise HTTPException(status_code=409, detail="Resource already booked for that time window")

    db_booking = models.Booking(**booking.dict(), booked_by=current_user.id)
    db.add(db_booking)
    db.commit()
    db.refresh(db_booking)
    return db_booking


@router.get("/", response_model=list[schemas.BookingOut])
def list_bookings(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    return db.query(models.Booking).order_by(models.Booking.start_time).all()


@router.delete("/{booking_id}", status_code=204)
def cancel_booking(
    booking_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    booking = db.query(models.Booking).filter(models.Booking.id == booking_id).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    if booking.booked_by != current_user.id:
        raise HTTPException(status_code=403, detail="Not your booking to cancel")
    db.delete(booking)
    db.commit()
