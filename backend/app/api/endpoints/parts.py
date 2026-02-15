"""
Parts and inventory endpoints
"""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_dispatcher
from app.core.crud import part_crud, truck_inventory_crud
from app.schemas.schemas import Part, PartCreate, PartUpdate, TruckInventoryItem, PartsUsedCreate
from app.models.models import User

router = APIRouter()


@router.get("/", response_model=List[Part])
def get_parts(
    skip: int = 0,
    limit: int = 100,
    search: str = None,
    category: str = None,
    trade_type: str = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get all parts"""
    if search:
        return part_crud.search(db, query=search, limit=limit)
    return part_crud.get_multi(db, skip=skip, limit=limit)


@router.post("/", response_model=Part, status_code=status.HTTP_201_CREATED)
def create_part(
    part_in: PartCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_dispatcher)
):
    """Create new part"""
    # Check if SKU exists
    existing = part_crud.get_by_sku(db, sku=part_in.sku)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="SKU already exists"
        )
    return part_crud.create(db, obj_in=part_in)


@router.get("/search")
def search_parts(
    query: str,
    limit: int = 20,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Search parts"""
    return part_crud.search(db, query=query, limit=limit)


@router.get("/{part_id}", response_model=Part)
def get_part(
    part_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get part by ID"""
    part = part_crud.get(db, id=part_id)
    if not part:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Part not found"
        )
    return part


@router.put("/{part_id}", response_model=Part)
def update_part(
    part_id: int,
    part_in: PartUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_dispatcher)
):
    """Update part"""
    part = part_crud.get(db, id=part_id)
    if not part:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Part not found"
        )
    return part_crud.update(db, db_obj=part, obj_in=part_in)


@router.delete("/{part_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_part(
    part_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_dispatcher)
):
    """Delete part"""
    part = part_crud.get(db, id=part_id)
    if not part:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Part not found"
        )
    # Soft delete
    part.is_active = False
    db.commit()
    return None


# ============== Truck Inventory ==============

@router.get("/truck/{technician_id}", response_model=List[TruckInventoryItem])
def get_truck_inventory(
    technician_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get technician's truck inventory"""
    return truck_inventory_crud.get_by_technician(db, technician_id=technician_id)


@router.put("/truck/{technician_id}/{part_id}")
def update_truck_inventory(
    technician_id: int,
    part_id: int,
    quantity: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_dispatcher)
):
    """Update part quantity in truck"""
    item = truck_inventory_crud.update_quantity(
        db, 
        technician_id=technician_id,
        part_id=part_id,
        quantity=quantity
    )
    return item


@router.get("/truck/{technician_id}/low-stock")
def get_low_stock(
    technician_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get low stock items for technician"""
    return truck_inventory_crud.get_low_stock(db, technician_id=technician_id)


@router.get("/reorder/suggestions")
def get_reorder_suggestions(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_dispatcher)
):
    """Get parts that need reordering"""
    return part_crud.get_low_stock(db)
