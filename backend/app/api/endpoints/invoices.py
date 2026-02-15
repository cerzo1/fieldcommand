"""
Invoice endpoints
"""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_dispatcher, require_accountant
from app.core.crud import invoice_crud
from app.schemas.schemas import Invoice, InvoiceCreate, InvoiceUpdate, Payment, PaymentCreate
from app.models.models import User

router = APIRouter()


@router.get("/", response_model=List[Invoice])
def get_invoices(
    skip: int = 0,
    limit: int = 100,
    status: str = None,
    customer_id: int = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get all invoices"""
    return invoice_crud.get_multi(db, skip=skip, limit=limit)


@router.get("/overdue", response_model=List[Invoice])
def get_overdue_invoices(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get overdue invoices"""
    return invoice_crud.get_overdue(db)


@router.post("/", response_model=Invoice, status_code=status.HTTP_201_CREATED)
def create_invoice(
    invoice_in: InvoiceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_dispatcher)
):
    """Create new invoice"""
    return invoice_crud.create(db, obj_in=invoice_in)


@router.get("/{invoice_id}", response_model=Invoice)
def get_invoice(
    invoice_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get invoice by ID"""
    invoice = invoice_crud.get(db, id=invoice_id)
    if not invoice:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invoice not found"
        )
    return invoice


@router.put("/{invoice_id}", response_model=Invoice)
def update_invoice(
    invoice_id: int,
    invoice_in: InvoiceUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_accountant)
):
    """Update invoice"""
    invoice = invoice_crud.get(db, id=invoice_id)
    if not invoice:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invoice not found"
        )
    return invoice_crud.update(db, db_obj=invoice, obj_in=invoice_in)


@router.post("/{invoice_id}/send")
def send_invoice(
    invoice_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_dispatcher)
):
    """Mark invoice as sent"""
    invoice = invoice_crud.get(db, id=invoice_id)
    if not invoice:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invoice not found"
        )
    from datetime import datetime
    invoice.status = "sent"
    invoice.sent_at = datetime.utcnow()
    db.commit()
    db.refresh(invoice)
    return invoice


@router.post("/{invoice_id}/payments", response_model=Payment)
def add_payment(
    invoice_id: int,
    payment_in: PaymentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_accountant)
):
    """Add payment to invoice"""
    payment_in.invoice_id = invoice_id
    return invoice_crud.add_payment(db, obj_in=payment_in, processed_by=current_user.id)


@router.get("/{invoice_id}/payments", response_model=List[Payment])
def get_payments(
    invoice_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get payments for invoice"""
    invoice = invoice_crud.get(db, id=invoice_id)
    if not invoice:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invoice not found"
        )
    return invoice.payments


@router.delete("/{invoice_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_invoice(
    invoice_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_accountant)
):
    """Delete invoice"""
    invoice = invoice_crud.get(db, id=invoice_id)
    if not invoice:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invoice not found"
        )
    invoice_crud.delete(db, id=invoice_id)
    return None
