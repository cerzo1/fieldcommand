"""
Customer management endpoints
"""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_dispatcher
from app.core.crud import customer_crud
from app.schemas.schemas import Customer, CustomerCreate, CustomerUpdate, CustomerList
from app.models.models import User

router = APIRouter()


@router.get("/", response_model=List[CustomerList])
def get_customers(
    skip: int = 0,
    limit: int = 100,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get all customers with optional search"""
    if search:
        return customer_crud.search(db, query=search, limit=limit)
    return customer_crud.get_multi(db, skip=skip, limit=limit)


@router.post("/", response_model=Customer, status_code=status.HTTP_201_CREATED)
def create_customer(
    customer_in: CustomerCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_dispatcher)
):
    """Create new customer"""
    return customer_crud.create(db, obj_in=customer_in)


@router.get("/search", response_model=List[CustomerList])
def search_customers(
    query: str = Query(..., min_length=2),
    limit: int = 20,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Search customers by name, phone, or email"""
    return customer_crud.search(db, query=query, limit=limit)


@router.get("/{customer_id}", response_model=Customer)
def get_customer(
    customer_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get customer by ID with equipment"""
    customer = customer_crud.get_with_equipment(db, customer_id=customer_id)
    if not customer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Customer not found"
        )
    return customer


@router.put("/{customer_id}", response_model=Customer)
def update_customer(
    customer_id: int,
    customer_in: CustomerUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_dispatcher)
):
    """Update customer"""
    customer = customer_crud.get(db, id=customer_id)
    if not customer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Customer not found"
        )
    return customer_crud.update(db, db_obj=customer, obj_in=customer_in)


@router.delete("/{customer_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_customer(
    customer_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_dispatcher)
):
    """Delete customer"""
    customer = customer_crud.get(db, id=customer_id)
    if not customer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Customer not found"
        )
    customer_crud.delete(db, id=customer_id)
    return None
