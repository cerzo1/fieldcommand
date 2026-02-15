"""
Technician-specific endpoints
"""

from typing import List, Optional
from datetime import date
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_dispatcher, require_technician
from app.core.crud import technician_crud, job_crud, truck_inventory_crud
from app.schemas.schemas import Technician, TechnicianUpdate, JobList, TechnicianLocationUpdate
from app.models.models import User

router = APIRouter()


@router.get("/", response_model=List[Technician])
def get_technicians(
    active_only: bool = True,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get all technicians"""
    if active_only:
        return technician_crud.get_active(db)
    return technician_crud.get_multi(db)


@router.get("/available")
def get_available_technicians(
    date: date,
    skills: Optional[List[str]] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_dispatcher)
):
    """Get available technicians for a date with optional skill filtering"""
    from datetime import datetime
    dt = datetime.combine(date, datetime.min.time())
    return technician_crud.get_available(db, date=dt, skills=skills)


@router.get("/{technician_id}", response_model=Technician)
def get_technician(
    technician_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get technician by ID"""
    tech = technician_crud.get(db, id=technician_id)
    if not tech:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Technician not found"
        )
    return tech


@router.put("/{technician_id}", response_model=Technician)
def update_technician(
    technician_id: int,
    tech_in: TechnicianUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_dispatcher)
):
    """Update technician profile"""
    tech = technician_crud.get(db, id=technician_id)
    if not tech:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Technician not found"
        )
    return technician_crud.update(db, db_obj=tech, obj_in=tech_in)


@router.post("/{technician_id}/location")
def update_location(
    technician_id: int,
    location: TechnicianLocationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update technician location"""
    # Check permissions
    if current_user.role.value not in ["admin", "dispatcher"]:
        tech = technician_crud.get_by_user_id(db, user_id=current_user.id)
        if not tech or tech.id != technician_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Can only update your own location"
            )
    
    tech = technician_crud.update_location(
        db, 
        technician_id=technician_id,
        latitude=location.latitude,
        longitude=location.longitude
    )
    return {"status": "success", "technician_id": technician_id}


@router.get("/{technician_id}/schedule")
def get_technician_schedule(
    technician_id: int,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get technician's job schedule"""
    jobs = job_crud.get_jobs_for_technician(
        db, 
        technician_id=technician_id,
        date_from=date_from,
        date_to=date_to
    )
    return jobs


@router.get("/{technician_id}/inventory")
def get_truck_inventory(
    technician_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get technician's truck inventory"""
    # Check permissions
    if current_user.role.value not in ["admin", "dispatcher"]:
        tech = technician_crud.get_by_user_id(db, user_id=current_user.id)
        if not tech or tech.id != technician_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Can only view your own inventory"
            )
    
    return truck_inventory_crud.get_by_technician(db, technician_id=technician_id)


@router.get("/{technician_id}/inventory/low-stock")
def get_low_stock(
    technician_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get low stock items for technician"""
    return truck_inventory_crud.get_low_stock(db, technician_id=technician_id)
