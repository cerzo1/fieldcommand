"""
Mobile app endpoints for technicians
"""

from typing import List, Optional
from datetime import date
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_technician
from app.core.crud import (
    job_crud, technician_crud, time_entry_crud,
    truck_inventory_crud, job_note_crud
)
from app.schemas.schemas import (
    JobList, TimeEntry, TimeEntryCreate, TimeEntryClockOut,
    JobNoteCreate, JobNote, TruckInventoryItem
)
from app.models.models import User, Technician

router = APIRouter()


def get_technician_for_user(db: Session, user_id: int) -> Optional[Technician]:
    """Get technician profile for current user"""
    return technician_crud.get_by_user_id(db, user_id=user_id)


@router.get("/my-schedule")
def get_my_schedule(
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_technician)
):
    """Get current technician's schedule"""
    tech = get_technician_for_user(db, current_user.id)
    if not tech:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Technician profile not found"
        )
    
    jobs = job_crud.get_jobs_for_technician(
        db,
        technician_id=tech.id,
        date_from=date_from,
        date_to=date_to
    )
    return jobs


@router.get("/my-today-jobs")
def get_my_today_jobs(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_technician)
):
    """Get technician's jobs for today"""
    today = date.today()
    return get_my_schedule(date_from=today, date_to=today, db=db, current_user=current_user)


@router.get("/jobs/{job_id}")
def get_job_details(
    job_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_technician)
):
    """Get job details with customer history"""
    tech = get_technician_for_user(db, current_user.id)
    if not tech:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Technician profile not found"
        )
    
    job = job_crud.get_with_details(db, job_id=job_id)
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found"
        )
    
    # Verify tech is assigned to this job
    if tech.id not in [t.id for t in job.technicians]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not assigned to this job"
        )
    
    return job


# ============== Time Tracking ==============

@router.post("/clock-in", response_model=TimeEntry)
def clock_in(
    entry_in: TimeEntryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_technician)
):
    """Clock in to a job"""
    tech = get_technician_for_user(db, current_user.id)
    if not tech:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Technician profile not found"
        )
    
    return time_entry_crud.clock_in(
        db,
        obj_in=entry_in,
        user_id=current_user.id,
        technician_id=tech.id
    )


@router.post("/clock-out", response_model=TimeEntry)
def clock_out(
    entry_in: TimeEntryClockOut,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_technician)
):
    """Clock out from current job"""
    return time_entry_crud.clock_out(db, user_id=current_user.id, obj_in=entry_in)


@router.get("/active-time-entry")
def get_active_time_entry(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_technician)
):
    """Get currently active time entry"""
    entry = time_entry_crud.get_active_for_user(db, user_id=current_user.id)
    return entry


# ============== Job Notes ==============

@router.post("/jobs/{job_id}/notes", response_model=JobNote)
def add_job_note(
    job_id: int,
    note_in: JobNoteCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_technician)
):
    """Add note to job"""
    tech = get_technician_for_user(db, current_user.id)
    if not tech:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Technician profile not found"
        )
    
    job = job_crud.get(db, id=job_id)
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found"
        )
    
    # Verify tech is assigned
    if tech.id not in [t.id for t in job.technicians]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not assigned to this job"
        )
    
    return job_note_crud.create(
        db,
        obj_in=note_in,
        job_id=job_id,
        user_id=current_user.id
    )


# ============== Status Updates ==============

@router.post("/jobs/{job_id}/status")
def update_job_status(
    job_id: int,
    status: str,
    notes: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_technician)
):
    """Update job status from mobile"""
    tech = get_technician_for_user(db, current_user.id)
    if not tech:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Technician profile not found"
        )
    
    job = job_crud.get(db, id=job_id)
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found"
        )
    
    # Verify tech is assigned
    if tech.id not in [t.id for t in job.technicians]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not assigned to this job"
        )
    
    from app.models.models import JobStatus
    return job_crud.update_status(db, job_id=job_id, status=status, notes=notes)


# ============== Truck Inventory ==============

@router.get("/my-inventory", response_model=List[TruckInventoryItem])
def get_my_inventory(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_technician)
):
    """Get current technician's truck inventory"""
    tech = get_technician_for_user(db, current_user.id)
    if not tech:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Technician profile not found"
        )
    
    return truck_inventory_crud.get_by_technician(db, technician_id=tech.id)


@router.get("/my-inventory/low-stock")
def get_my_low_stock(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_technician)
):
    """Get low stock items for current technician"""
    tech = get_technician_for_user(db, current_user.id)
    if not tech:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Technician profile not found"
        )
    
    return truck_inventory_crud.get_low_stock(db, technician_id=tech.id)


@router.put("/my-inventory/{part_id}")
def update_inventory_quantity(
    part_id: int,
    quantity: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_technician)
):
    """Update part quantity in truck"""
    tech = get_technician_for_user(db, current_user.id)
    if not tech:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Technician profile not found"
        )
    
    return truck_inventory_crud.update_quantity(
        db,
        technician_id=tech.id,
        part_id=part_id,
        quantity=quantity
    )


# ============== Customer Info ==============

@router.get("/jobs/{job_id}/customer-history")
def get_customer_history(
    job_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_technician)
):
    """Get customer history for a job"""
    tech = get_technician_for_user(db, current_user.id)
    if not tech:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Technician profile not found"
        )
    
    job = job_crud.get(db, id=job_id)
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found"
        )
    
    # Verify tech is assigned
    if tech.id not in [t.id for t in job.technicians]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not assigned to this job"
        )
    
    # Get previous jobs for this customer
    previous_jobs = db.query(job_crud.model).filter(
        job_crud.model.customer_id == job.customer_id,
        job_crud.model.id != job_id
    ).order_by(job_crud.model.created_at.desc()).limit(10).all()
    
    return {
        "customer": job.customer,
        "equipment": job.customer.equipment if job.customer else [],
        "previous_jobs": previous_jobs
    }


# ============== Location Updates ==============

@router.post("/update-location")
def update_location(
    latitude: float,
    longitude: float,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_technician)
):
    """Update technician's current location"""
    tech = get_technician_for_user(db, current_user.id)
    if not tech:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Technician profile not found"
        )
    
    technician_crud.update_location(db, tech.id, latitude, longitude)
    
    return {"status": "success"}
