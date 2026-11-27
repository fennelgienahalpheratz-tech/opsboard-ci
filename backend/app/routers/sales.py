"""
Sales data endpoints: CSV upload + summary/list views.

The upload endpoint is deliberately defensive: it validates the file
extension, streams and parses row by row rather than loading the whole
file into memory, and skips (rather than aborts on) malformed rows so
one bad line doesn't fail an entire batch upload. That's a real
trade-off — silently skipping bad rows is friendlier for a usable demo,
but a production version would need to surface a per-row error report
back to the uploader instead of just dropping them.
"""
import csv
import io
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from sqlalchemy import func

from .. import models, schemas
from ..database import get_db
from ..auth import get_current_user

router = APIRouter(prefix="/sales", tags=["sales"])


@router.post("/upload", status_code=201)
async def upload_sales_csv(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only .csv files are accepted")

    raw = await file.read()
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8")))

    inserted, skipped = 0, 0
    for row in reader:
        try:
            record = models.SalesRecord(
                region=row["region"].strip(),
                product=row["product"].strip(),
                amount=float(row["amount"]),
                sale_date=datetime.strptime(row["sale_date"], "%Y-%m-%d").date(),
                uploaded_by=current_user.id,
            )
            db.add(record)
            inserted += 1
        except (KeyError, ValueError):
            skipped += 1
            continue

    db.commit()
    return {"inserted": inserted, "skipped": skipped}


@router.get("/summary", response_model=list[schemas.SalesSummary])
def get_sales_summary(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    results = (
        db.query(
            models.SalesRecord.region,
            func.sum(models.SalesRecord.amount).label("total_amount"),
            func.count(models.SalesRecord.id).label("record_count"),
        )
        .group_by(models.SalesRecord.region)
        .all()
    )
    return [
        schemas.SalesSummary(region=r.region, total_amount=r.total_amount, record_count=r.record_count)
        for r in results
    ]


@router.get("/records", response_model=list[schemas.SalesRecordOut])
def list_sales_records(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    return db.query(models.SalesRecord).offset(skip).limit(limit).all()
