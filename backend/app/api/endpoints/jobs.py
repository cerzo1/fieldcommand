"""
Job management endpoints
"""

from typing import List, Optional
from datetime import date
from fastapi import APIRouter, Depends, HTTPException, status, Query, UploadFile, File
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_dispatcher, require_technician
from app.core.crud import job_crud, job_note_crud, job_photo_crud
from app.schemas.schemas import (
    Job, JobCreate, JobUpdate, JobList, JobDetail, 
    JobStatusUpdate, JobDispatch, JobFilter,
    JobNote, JobNoteCreate, JobPhoto
)
from app.models.models import User, JobStatus

router = APIRouter()


@router.get("/", response_model=List[JobList])
def get_jobs(
    skip: int = 0,
    limit: int = 100,
    status: Optional[str] = None,
    job_type: Optional[str] = None,
    priority: Optional[str] = None,
    customer_id: Optional[int] = None,
    technician_id: Optional[int] = None,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get all jobs with filtering"""
    filters = JobFilter(
        status=status,
        job_type=job_type,
        priority=priority,
        customer_id=customer_id,
        technician_id=technician_id,
        date_from=date_from,
        date_to=date_to,
        search=search
    )
    jobs, total = job_crud.filter_jobs(db, filters=filters, skip=skip, limit=limit)
    return jobs


@router.get("/today", response_model=List[JobList])
def get_today_jobs(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get today's jobs"""
    return job_crud.get_today_jobs(db)


@router.post("/", response_model=Job, status_code=status.HTTP_201_CREATED)
def create_job(
    job_in: JobCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_dispatcher)
):
    """Create new job"""
    return job_crud.create(db, obj_in=job_in, created_by=current_user.id)


@router.get("/{job_id}", response_model=JobDetail)
def get_job(
    job_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get job details"""
    job = job_crud.get_with_details(db, job_id=job_id)
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found"
        )
    return job


@router.put("/{job_id}", response_model=Job)
def update_job(
    job_id: int,
    job_in: JobUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_dispatcher)
):
    """Update job"""
    job = job_crud.get(db, id=job_id)
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found"
        )
    
    # Handle technician assignment separately
    if job_in.technician_ids is not None:
        job = job_crud.assign_technicians(db, job_id=job_id, technician_ids=job_in.technician_ids)
        job_in.technician_ids = None  # Remove from update dict
    
    return job_crud.update(db, db_obj=job, obj_in=job_in)


@router.patch("/{job_id}/status")
def update_job_status(
    job_id: int,
    status_update: JobStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_technician)
):
    """Update job status"""
    job = job_crud.update_status(
        db, 
        job_id=job_id, 
        status=status_update.status,
        notes=status_update.notes
    )
    return job


@router.post("/{job_id}/dispatch")
def dispatch_job(
    job_id: int,
    dispatch: JobDispatch,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_dispatcher)
):
    """Dispatch job to technicians"""
    job = job_crud.get(db, id=job_id)
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found"
        )
    
    # Update scheduled time and assign technicians
    job.scheduled_date = dispatch.scheduled_date
    job = job_crud.assign_technicians(db, job_id=job_id, technician_ids=dispatch.technician_ids)
    job = job_crud.update_status(db, job_id=job_id, status=JobStatus.DISPATCHED, notes=dispatch.notes)
    
    return job


# ============== Job Notes ==============

@router.get("/{job_id}/notes", response_model=List[JobNote])
def get_job_notes(
    job_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get all notes for a job"""
    return job_note_crud.get_by_job(db, job_id=job_id)


@router.post("/{job_id}/notes", response_model=JobNote)
def add_job_note(
    job_id: int,
    note_in: JobNoteCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_technician)
):
    """Add note to job"""
    return job_note_crud.create(db, obj_in=note_in, job_id=job_id, user_id=current_user.id)


# ============== Job Photos ==============

@router.get("/{job_id}/photos", response_model=List[JobPhoto])
def get_job_photos(
    job_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get all photos for a job"""
    return job_photo_crud.get_by_job(db, job_id=job_id)


@router.post("/{job_id}/photos")
def upload_job_photo(
    job_id: int,
    photo_type: str = "general",
    description: Optional[str] = None,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_technician)
):
    """Upload photo for job"""
    import os
    import uuid
    from pathlib import Path
    
    # Save file
    upload_dir = Path("uploads/jobs") / str(job_id)
    upload_dir.mkdir(parents=True, exist_ok=True)
    
    file_ext = file.filename.split(".")[-1]
    file_name = f"{uuid.uuid4()}.{file_ext}"
    file_path = upload_dir / file_name
    
    with open(file_path, "wb") as f:
        content = file.file.read()
        f.write(content)
    
    # Create thumbnail (simplified)
    thumbnail_path = None
    
    photo = job_photo_crud.create(
        db,
        job_id=job_id,
        user_id=current_user.id,
        file_path=str(file_path),
        thumbnail_path=thumbnail_path,
        photo_type=photo_type,
        description=description
    )
    
    return photo
