"""
User management endpoints
"""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_admin
from app.core.crud import user_crud, technician_crud
from app.schemas.schemas import User, UserCreate, UserUpdate, Technician, TechnicianCreate, TechnicianUpdate
from app.models.models import User as UserModel

router = APIRouter()


@router.get("/", response_model=List[User])
def get_users(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(require_admin)
):
    """Get all users (admin only)"""
    return user_crud.get_multi(db, skip=skip, limit=limit)


@router.post("/", response_model=User, status_code=status.HTTP_201_CREATED)
def create_user(
    user_in: UserCreate,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(require_admin)
):
    """Create new user (admin only)"""
    existing = user_crud.get_by_email(db, email=user_in.email)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    return user_crud.create(db, obj_in=user_in)


@router.get("/{user_id}", response_model=User)
def get_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """Get user by ID"""
    user = user_crud.get(db, id=user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    return user


@router.put("/{user_id}", response_model=User)
def update_user(
    user_id: int,
    user_in: UserUpdate,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(require_admin)
):
    """Update user (admin only)"""
    user = user_crud.get(db, id=user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    return user_crud.update(db, db_obj=user, obj_in=user_in)


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(require_admin)
):
    """Delete user (admin only)"""
    user = user_crud.get(db, id=user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    user_crud.delete(db, id=user_id)
    return None


# ============== Technician Management ==============

@router.get("/technicians/", response_model=List[Technician])
def get_technicians(
    skip: int = 0,
    limit: int = 100,
    active_only: bool = True,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """Get all technicians"""
    if active_only:
        return technician_crud.get_active(db)
    return technician_crud.get_multi(db, skip=skip, limit=limit)


@router.post("/technicians/", response_model=Technician, status_code=status.HTTP_201_CREATED)
def create_technician(
    tech_in: TechnicianCreate,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(require_admin)
):
    """Create technician profile (admin only)"""
    return technician_crud.create(db, obj_in=tech_in)


@router.get("/technicians/{technician_id}", response_model=Technician)
def get_technician(
    technician_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """Get technician by ID"""
    tech = technician_crud.get(db, id=technician_id)
    if not tech:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Technician not found"
        )
    return tech


@router.put("/technicians/{technician_id}", response_model=Technician)
def update_technician(
    technician_id: int,
    tech_in: TechnicianUpdate,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(require_admin)
):
    """Update technician (admin only)"""
    tech = technician_crud.get(db, id=technician_id)
    if not tech:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Technician not found"
        )
    return technician_crud.update(db, db_obj=tech, obj_in=tech_in)


@router.post("/technicians/{technician_id}/location")
def update_technician_location(
    technician_id: int,
    latitude: float,
    longitude: float,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_user)
):
    """Update technician location (tech can update their own)"""
    # Allow tech to update their own location or admin any
    if current_user.role.value != "admin":
        tech = technician_crud.get_by_user_id(db, user_id=current_user.id)
        if not tech or tech.id != technician_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Can only update your own location"
            )
    
    tech = technician_crud.update_location(db, technician_id, latitude, longitude)
    return {"status": "success", "technician_id": technician_id, "latitude": latitude, "longitude": longitude}
