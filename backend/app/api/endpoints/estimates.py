"""
Estimate endpoints
"""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_dispatcher
from app.core.crud import estimate_crud
from app.schemas.schemas import Estimate, EstimateCreate, EstimateUpdate, Job
from app.models.models import User

router = APIRouter()


@router.get("/", response_model=List[Estimate])
def get_estimates(
    skip: int = 0,
    limit: int = 100,
    customer_id: int = None,
    status: str = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get all estimates"""
    # Would add filtering in real implementation
    return estimate_crud.get_multi(db, skip=skip, limit=limit)


@router.post("/", response_model=Estimate, status_code=status.HTTP_201_CREATED)
def create_estimate(
    estimate_in: EstimateCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_dispatcher)
):
    """Create new estimate"""
    return estimate_crud.create(db, obj_in=estimate_in, created_by=current_user.id)


@router.get("/{estimate_id}", response_model=Estimate)
def get_estimate(
    estimate_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get estimate by ID"""
    estimate = estimate_crud.get(db, id=estimate_id)
    if not estimate:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Estimate not found"
        )
    return estimate


@router.put("/{estimate_id}", response_model=Estimate)
def update_estimate(
    estimate_id: int,
    estimate_in: EstimateUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_dispatcher)
):
    """Update estimate"""
    estimate = estimate_crud.get(db, id=estimate_id)
    if not estimate:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Estimate not found"
        )
    return estimate_crud.update(db, db_obj=estimate, obj_in=estimate_in)


@router.post("/{estimate_id}/send")
def send_estimate(
    estimate_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_dispatcher)
):
    """Mark estimate as sent"""
    estimate = estimate_crud.get(db, id=estimate_id)
    if not estimate:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Estimate not found"
        )
    from datetime import datetime
    estimate.status = "sent"
    estimate.sent_at = datetime.utcnow()
    db.commit()
    db.refresh(estimate)
    return estimate


@router.post("/{estimate_id}/accept")
def accept_estimate(
    estimate_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_dispatcher)
):
    """Mark estimate as accepted"""
    estimate = estimate_crud.get(db, id=estimate_id)
    if not estimate:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Estimate not found"
        )
    from datetime import datetime
    estimate.status = "accepted"
    estimate.signed_at = datetime.utcnow()
    db.commit()
    db.refresh(estimate)
    return estimate


@router.post("/{estimate_id}/convert", response_model=Job)
def convert_to_job(
    estimate_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_dispatcher)
):
    """Convert estimate to job"""
    return estimate_crud.convert_to_job(db, estimate_id=estimate_id)


@router.delete("/{estimate_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_estimate(
    estimate_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_dispatcher)
):
    """Delete estimate"""
    estimate = estimate_crud.get(db, id=estimate_id)
    if not estimate:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Estimate not found"
        )
    estimate_crud.delete(db, id=estimate_id)
    return None
