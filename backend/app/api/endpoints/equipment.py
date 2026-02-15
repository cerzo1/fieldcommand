"""
Equipment management endpoints
"""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_dispatcher
from app.core.crud import equipment_crud
from app.schemas.schemas import Equipment, EquipmentCreate, EquipmentUpdate
from app.models.models import User

router = APIRouter()


@router.get("/customer/{customer_id}", response_model=List[Equipment])
def get_customer_equipment(
    customer_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get all equipment for a customer"""
    return equipment_crud.get_by_customer(db, customer_id=customer_id)


@router.post("/", response_model=Equipment, status_code=status.HTTP_201_CREATED)
def create_equipment(
    equipment_in: EquipmentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_dispatcher)
):
    """Create new equipment record"""
    return equipment_crud.create(db, obj_in=equipment_in)


@router.get("/{equipment_id}", response_model=Equipment)
def get_equipment(
    equipment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get equipment by ID"""
    equipment = equipment_crud.get(db, id=equipment_id)
    if not equipment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Equipment not found"
        )
    return equipment


@router.put("/{equipment_id}", response_model=Equipment)
def update_equipment(
    equipment_id: int,
    equipment_in: EquipmentUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_dispatcher)
):
    """Update equipment"""
    equipment = equipment_crud.get(db, id=equipment_id)
    if not equipment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Equipment not found"
        )
    return equipment_crud.update(db, db_obj=equipment, obj_in=equipment_in)


@router.delete("/{equipment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_equipment(
    equipment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_dispatcher)
):
    """Delete equipment"""
    equipment = equipment_crud.get(db, id=equipment_id)
    if not equipment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Equipment not found"
        )
    equipment_crud.delete(db, id=equipment_id)
    return None


@router.get("/maintenance/upcoming")
def get_upcoming_maintenance(
    days: int = 30,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_dispatcher)
):
    """Get equipment with upcoming maintenance"""
    return equipment_crud.get_upcoming_maintenance(db, days=days)
