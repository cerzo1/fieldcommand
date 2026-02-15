"""
CRUD operations for all models
"""

from typing import List, Optional, Type, TypeVar, Generic, Any
from datetime import datetime, date
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func, desc, asc, and_, or_
from fastapi import HTTPException, status

from app.models.models import (
    User, Customer, Technician, Job, Equipment, Estimate, Invoice,
    Part, JobNote, JobPhoto, TimeEntry, Notification, Payment,
    TruckInventory, PartsUsed, LineItem, job_technicians
)
from app.schemas.schemas import *

ModelType = TypeVar("ModelType")
CreateSchemaType = TypeVar("CreateSchemaType")
UpdateSchemaType = TypeVar("UpdateSchemaType")


class BaseCRUD(Generic[ModelType, CreateSchemaType, UpdateSchemaType]):
    """Base CRUD class"""
    
    def __init__(self, model: Type[ModelType]):
        self.model = model
    
    def get(self, db: Session, id: int) -> Optional[ModelType]:
        return db.query(self.model).filter(self.model.id == id).first()
    
    def get_multi(
        self, 
        db: Session, 
        *, 
        skip: int = 0, 
        limit: int = 100,
        order_by: str = "id"
    ) -> List[ModelType]:
        return db.query(self.model).order_by(desc(order_by)).offset(skip).limit(limit).all()
    
    def create(self, db: Session, *, obj_in: CreateSchemaType) -> ModelType:
        obj_in_data = obj_in.model_dump(exclude_unset=True)
        db_obj = self.model(**obj_in_data)
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj
    
    def update(
        self, 
        db: Session, 
        *, 
        db_obj: ModelType, 
        obj_in: UpdateSchemaType | dict
    ) -> ModelType:
        obj_data = obj_in if isinstance(obj_in, dict) else obj_in.model_dump(exclude_unset=True)
        for field, value in obj_data.items():
            setattr(db_obj, field, value)
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj
    
    def delete(self, db: Session, *, id: int) -> ModelType:
        obj = db.query(self.model).get(id)
        if obj:
            db.delete(obj)
            db.commit()
        return obj


# ============== User CRUD ==============

class UserCRUD(BaseCRUD[User, UserCreate, UserUpdate]):
    def get_by_email(self, db: Session, email: str) -> Optional[User]:
        return db.query(User).filter(User.email == email).first()
    
    def create(self, db: Session, *, obj_in: UserCreate) -> User:
        from app.core.security import get_password_hash
        
        db_obj = User(
            email=obj_in.email,
            hashed_password=get_password_hash(obj_in.password),
            first_name=obj_in.first_name,
            last_name=obj_in.last_name,
            phone=obj_in.phone,
            role=obj_in.role
        )
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj


# ============== Customer CRUD ==============

class CustomerCRUD(BaseCRUD[Customer, CustomerCreate, CustomerUpdate]):
    def search(self, db: Session, query: str, limit: int = 20) -> List[Customer]:
        return db.query(Customer).filter(
            or_(
                Customer.first_name.ilike(f"%{query}%"),
                Customer.last_name.ilike(f"%{query}%"),
                Customer.company_name.ilike(f"%{query}%"),
                Customer.phone.ilike(f"%{query}%"),
                Customer.email.ilike(f"%{query}%")
            )
        ).limit(limit).all()
    
    def get_with_equipment(self, db: Session, customer_id: int) -> Optional[Customer]:
        return db.query(Customer).options(
            joinedload(Customer.equipment)
        ).filter(Customer.id == customer_id).first()


# ============== Technician CRUD ==============

class TechnicianCRUD(BaseCRUD[Technician, TechnicianCreate, TechnicianUpdate]):
    def get_active(self, db: Session) -> List[Technician]:
        return db.query(Technician).filter(Technician.is_active == True).all()
    
    def get_by_user_id(self, db: Session, user_id: int) -> Optional[Technician]:
        return db.query(Technician).filter(Technician.user_id == user_id).first()
    
    def update_location(
        self, 
        db: Session, 
        technician_id: int, 
        latitude: float, 
        longitude: float
    ) -> Technician:
        technician = self.get(db, technician_id)
        if technician:
            technician.current_latitude = latitude
            technician.current_longitude = longitude
            technician.location_updated_at = datetime.utcnow()
            db.commit()
            db.refresh(technician)
        return technician
    
    def get_available(
        self, 
        db: Session, 
        date: datetime,
        skills: List[str] = None
    ) -> List[Technician]:
        """Get technicians available on a given date with optional skill filtering"""
        query = db.query(Technician).filter(Technician.is_active == True)
        
        if skills:
            skill_filters = []
            if "hvac" in skills:
                skill_filters.append(Technician.hvac_certified == True)
            if "plumbing" in skills:
                skill_filters.append(Technician.plumbing_certified == True)
            if "electrical" in skills:
                skill_filters.append(Technician.electrical_certified == True)
            
            if skill_filters:
                query = query.filter(or_(*skill_filters))
        
        return query.all()


# ============== Job CRUD ==============

class JobCRUD(BaseCRUD[Job, JobCreate, JobUpdate]):
    def get_by_job_number(self, db: Session, job_number: str) -> Optional[Job]:
        return db.query(Job).filter(Job.job_number == job_number).first()
    
    def generate_job_number(self, db: Session) -> str:
        """Generate unique job number: JOB-YYYYMMDD-XXXX"""
        today = datetime.now()
        date_prefix = today.strftime("JOB-%Y%m%d")
        
        # Get count of jobs today
        count = db.query(Job).filter(
            func.date(Job.created_at) == today.date()
        ).count()
        
        return f"{date_prefix}-{count + 1:04d}"
    
    def create(self, db: Session, *, obj_in: JobCreate, created_by: int) -> Job:
        job_number = self.generate_job_number(db)
        
        db_obj = Job(
            job_number=job_number,
            customer_id=obj_in.customer_id,
            created_by=created_by,
            job_type=obj_in.job_type,
            title=obj_in.title,
            description=obj_in.description,
            special_instructions=obj_in.special_instructions,
            priority=obj_in.priority,
            scheduled_date=obj_in.scheduled_date,
            estimated_duration_hours=obj_in.estimated_duration_hours,
            service_address=obj_in.service_address,
            service_city=obj_in.service_city,
            service_state=obj_in.service_state,
            service_zip=obj_in.service_zip,
            equipment_id=obj_in.equipment_id
        )
        
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        
        # Add technicians
        if obj_in.technician_ids:
            technicians = db.query(Technician).filter(
                Technician.id.in_(obj_in.technician_ids)
            ).all()
            db_obj.technicians = technicians
            db.commit()
        
        return db_obj
    
    def get_with_details(self, db: Session, job_id: int) -> Optional[Job]:
        return db.query(Job).options(
            joinedload(Job.customer),
            joinedload(Job.technicians),
            joinedload(Job.equipment),
            joinedload(Job.notes),
            joinedload(Job.photos),
            joinedload(Job.time_entries)
        ).filter(Job.id == job_id).first()
    
    def filter_jobs(
        self,
        db: Session,
        filters: JobFilter,
        skip: int = 0,
        limit: int = 100
    ) -> tuple[List[Job], int]:
        query = db.query(Job)
        
        if filters.status:
            query = query.filter(Job.status == filters.status)
        if filters.job_type:
            query = query.filter(Job.job_type == filters.job_type)
        if filters.priority:
            query = query.filter(Job.priority == filters.priority)
        if filters.customer_id:
            query = query.filter(Job.customer_id == filters.customer_id)
        if filters.technician_id:
            query = query.join(Job.technicians).filter(
                Technician.id == filters.technician_id
            )
        if filters.date_from:
            query = query.filter(Job.scheduled_date >= filters.date_from)
        if filters.date_to:
            query = query.filter(Job.scheduled_date <= filters.date_to)
        if filters.search:
            search_filter = or_(
                Job.title.ilike(f"%{filters.search}%"),
                Job.job_number.ilike(f"%{filters.search}%"),
                Job.description.ilike(f"%{filters.search}%")
            )
            query = query.filter(search_filter)
        
        total = query.count()
        jobs = query.order_by(desc(Job.created_at)).offset(skip).limit(limit).all()
        return jobs, total
    
    def get_today_jobs(self, db: Session) -> List[Job]:
        today = date.today()
        return db.query(Job).filter(
            func.date(Job.scheduled_date) == today
        ).options(
            joinedload(Job.customer),
            joinedload(Job.technicians)
        ).all()
    
    def get_jobs_for_technician(
        self, 
        db: Session, 
        technician_id: int,
        date_from: Optional[date] = None,
        date_to: Optional[date] = None
    ) -> List[Job]:
        query = db.query(Job).join(Job.technicians).filter(
            Technician.id == technician_id
        )
        
        if date_from:
            query = query.filter(func.date(Job.scheduled_date) >= date_from)
        if date_to:
            query = query.filter(func.date(Job.scheduled_date) <= date_to)
        
        return query.order_by(asc(Job.scheduled_date)).all()
    
    def update_status(
        self, 
        db: Session, 
        job_id: int, 
        status: str,
        notes: Optional[str] = None
    ) -> Job:
        job = self.get(db, job_id)
        if not job:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Job not found"
            )
        
        old_status = job.status
        job.status = status
        
        # Update timestamps based on status
        if status == "dispatched" and old_status != "dispatched":
            job.dispatched_at = datetime.utcnow()
        elif status == "in_progress" and old_status != "in_progress":
            job.started_at = datetime.utcnow()
        elif status == "completed" and old_status != "completed":
            job.completed_at = datetime.utcnow()
        
        # Add status change note
        if notes:
            note = JobNote(
                job_id=job_id,
                note_type="status_change",
                content=f"Status changed from {old_status} to {status}. {notes}",
                is_private=True
            )
            db.add(note)
        
        db.commit()
        db.refresh(job)
        return job
    
    def assign_technicians(
        self, 
        db: Session, 
        job_id: int, 
        technician_ids: List[int]
    ) -> Job:
        job = self.get(db, job_id)
        if not job:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Job not found"
            )
        
        technicians = db.query(Technician).filter(
            Technician.id.in_(technician_ids)
        ).all()
        
        job.technicians = technicians
        db.commit()
        db.refresh(job)
        return job


# ============== Equipment CRUD ==============

class EquipmentCRUD(BaseCRUD[Equipment, EquipmentCreate, EquipmentUpdate]):
    def get_by_customer(self, db: Session, customer_id: int) -> List[Equipment]:
        return db.query(Equipment).filter(
            Equipment.customer_id == customer_id
        ).all()
    
    def get_upcoming_maintenance(
        self, 
        db: Session, 
        days: int = 30
    ) -> List[Equipment]:
        from datetime import timedelta
        future_date = datetime.now() + timedelta(days=days)
        
        return db.query(Equipment).filter(
            Equipment.next_service_date <= future_date,
            Equipment.is_active == True
        ).options(
            joinedload(Equipment.customer)
        ).all()


# ============== Estimate CRUD ==============

class EstimateCRUD(BaseCRUD[Estimate, EstimateCreate, EstimateUpdate]):
    def generate_estimate_number(self, db: Session) -> str:
        """Generate unique estimate number: EST-YYYYMMDD-XXXX"""
        today = datetime.now()
        date_prefix = today.strftime("EST-%Y%m%d")
        count = db.query(Estimate).filter(
            func.date(Estimate.created_at) == today.date()
        ).count()
        return f"{date_prefix}-{count + 1:04d}"
    
    def create(self, db: Session, *, obj_in: EstimateCreate, created_by: int) -> Estimate:
        estimate_number = self.generate_estimate_number(db)
        
        # Calculate totals
        subtotal = sum(
            item.unit_price * item.quantity 
            for item in obj_in.line_items
        )
        tax_rate = 0.08  # Default 8% tax
        tax_amount = subtotal * tax_rate
        total = subtotal + tax_amount
        
        db_obj = Estimate(
            estimate_number=estimate_number,
            customer_id=obj_in.customer_id,
            created_by=created_by,
            title=obj_in.title,
            description=obj_in.description,
            pricing_type=obj_in.pricing_type,
            subtotal=subtotal,
            tax_amount=tax_amount,
            total_amount=total,
            valid_until=obj_in.valid_until
        )
        
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        
        # Add line items
        for item_data in obj_in.line_items:
            line_item = LineItem(
                item_type=item_data.item_type,
                description=item_data.description,
                quantity=item_data.quantity,
                unit=item_data.unit,
                unit_price=item_data.unit_price,
                total_price=item_data.unit_price * item_data.quantity,
                taxable=item_data.taxable
            )
            db.add(line_item)
            db_obj.line_items.append(line_item)
        
        db.commit()
        db.refresh(db_obj)
        return db_obj
    
    def convert_to_job(self, db: Session, estimate_id: int) -> Job:
        estimate = self.get(db, estimate_id)
        if not estimate:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Estimate not found"
            )
        
        if estimate.status != "accepted":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Estimate must be accepted before converting to job"
            )
        
        # Create job from estimate
        job = Job(
            customer_id=estimate.customer_id,
            created_by=estimate.created_by,
            job_type=JobType.SERVICE_CALL,  # Default, can be updated
            title=estimate.title,
            description=estimate.description,
            estimated_cost=estimate.total_amount,
            status=JobStatus.SCHEDULED,
            estimate_id=estimate.id
        )
        
        db.add(job)
        estimate.status = EstimateStatus.CONVERTED
        db.commit()
        db.refresh(job)
        return job


# ============== Invoice CRUD ==============

class InvoiceCRUD(BaseCRUD[Invoice, InvoiceCreate, InvoiceUpdate]):
    def generate_invoice_number(self, db: Session) -> str:
        """Generate unique invoice number: INV-YYYYMMDD-XXXX"""
        today = datetime.now()
        date_prefix = today.strftime("INV-%Y%m%d")
        count = db.query(Invoice).filter(
            func.date(Invoice.created_at) == today.date()
        ).count()
        return f"{date_prefix}-{count + 1:04d}"
    
    def create(self, db: Session, *, obj_in: InvoiceCreate) -> Invoice:
        invoice_number = self.generate_invoice_number(db)
        
        subtotal = sum(
            item.unit_price * item.quantity 
            for item in obj_in.line_items
        )
        tax_rate = 0.08
        tax_amount = subtotal * tax_rate
        total = subtotal + tax_amount
        
        db_obj = Invoice(
            invoice_number=invoice_number,
            customer_id=obj_in.customer_id,
            job_id=obj_in.job_id,
            title=obj_in.title,
            description=obj_in.description,
            subtotal=subtotal,
            tax_rate=tax_rate,
            tax_amount=tax_amount,
            total_amount=total,
            balance_due=total,
            due_date=obj_in.due_date
        )
        
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        
        # Add line items
        for item_data in obj_in.line_items:
            line_item = LineItem(
                item_type=item_data.item_type,
                description=item_data.description,
                quantity=item_data.quantity,
                unit=item_data.unit,
                unit_price=item_data.unit_price,
                total_price=item_data.unit_price * item_data.quantity,
                taxable=item_data.taxable
            )
            db.add(line_item)
            db_obj.line_items.append(line_item)
        
        db.commit()
        db.refresh(db_obj)
        return db_obj
    
    def get_overdue(self, db: Session) -> List[Invoice]:
        return db.query(Invoice).filter(
            Invoice.status != InvoiceStatus.PAID,
            Invoice.due_date < datetime.now()
        ).options(
            joinedload(Invoice.customer)
        ).all()
    
    def add_payment(self, db: Session, *, obj_in: PaymentCreate, processed_by: int) -> Payment:
        invoice = self.get(db, obj_in.invoice_id)
        if not invoice:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Invoice not found"
            )
        
        payment = Payment(
            invoice_id=obj_in.invoice_id,
            amount=obj_in.amount,
            payment_method=obj_in.payment_method,
            check_number=obj_in.check_number,
            notes=obj_in.notes,
            processed_by=processed_by
        )
        
        db.add(payment)
        
        # Update invoice
        invoice.amount_paid += obj_in.amount
        invoice.balance_due = invoice.total_amount - invoice.amount_paid
        
        if invoice.balance_due <= 0:
            invoice.status = InvoiceStatus.PAID
            invoice.paid_at = datetime.utcnow()
        elif invoice.amount_paid > 0:
            invoice.status = InvoiceStatus.PARTIAL
        
        db.commit()
        db.refresh(payment)
        return payment


# ============== Part/Inventory CRUD ==============

class PartCRUD(BaseCRUD[Part, PartCreate, PartUpdate]):
    def get_by_sku(self, db: Session, sku: str) -> Optional[Part]:
        return db.query(Part).filter(Part.sku == sku).first()
    
    def search(self, db: Session, query: str, limit: int = 20) -> List[Part]:
        return db.query(Part).filter(
            or_(
                Part.name.ilike(f"%{query}%"),
                Part.sku.ilike(f"%{query}%"),
                Part.description.ilike(f"%{query}%")
            ),
            Part.is_active == True
        ).limit(limit).all()
    
    def get_low_stock(self, db: Session) -> List[Part]:
        """Get parts that need reordering across all trucks"""
        return db.query(Part).filter(
            Part.is_inventory_item == True,
            Part.is_active == True
        ).all()


class TruckInventoryCRUD:
    def get_by_technician(self, db: Session, technician_id: int) -> List[TruckInventory]:
        return db.query(TruckInventory).filter(
            TruckInventory.technician_id == technician_id
        ).options(
            joinedload(TruckInventory.part)
        ).all()
    
    def get_low_stock(self, db: Session, technician_id: int) -> List[TruckInventory]:
        return db.query(TruckInventory).filter(
            TruckInventory.technician_id == technician_id,
            TruckInventory.quantity <= TruckInventory.min_quantity
        ).options(
            joinedload(TruckInventory.part)
        ).all()
    
    def update_quantity(
        self, 
        db: Session, 
        technician_id: int, 
        part_id: int, 
        quantity: int
    ) -> TruckInventory:
        item = db.query(TruckInventory).filter(
            TruckInventory.technician_id == technician_id,
            TruckInventory.part_id == part_id
        ).first()
        
        if item:
            item.quantity = quantity
            item.updated_at = datetime.utcnow()
        else:
            item = TruckInventory(
                technician_id=technician_id,
                part_id=part_id,
                quantity=quantity
            )
            db.add(item)
        
        db.commit()
        db.refresh(item)
        return item


# ============== Job Notes & Photos CRUD ==============

class JobNoteCRUD(BaseCRUD[JobNote, JobNoteCreate, Any]):
    def get_by_job(self, db: Session, job_id: int) -> List[JobNote]:
        return db.query(JobNote).filter(
            JobNote.job_id == job_id
        ).order_by(desc(JobNote.created_at)).all()
    
    def create(
        self, 
        db: Session, 
        *, 
        obj_in: JobNoteCreate, 
        job_id: int, 
        user_id: int
    ) -> JobNote:
        db_obj = JobNote(
            job_id=job_id,
            user_id=user_id,
            note_type=obj_in.note_type,
            content=obj_in.content,
            is_private=obj_in.is_private
        )
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj


class JobPhotoCRUD:
    def get_by_job(self, db: Session, job_id: int) -> List[JobPhoto]:
        return db.query(JobPhoto).filter(
            JobPhoto.job_id == job_id
        ).order_by(desc(JobPhoto.uploaded_at)).all()
    
    def create(
        self, 
        db: Session, 
        *, 
        job_id: int, 
        user_id: int,
        file_path: str,
        thumbnail_path: Optional[str] = None,
        photo_type: str = "general",
        description: Optional[str] = None
    ) -> JobPhoto:
        db_obj = JobPhoto(
            job_id=job_id,
            user_id=user_id,
            file_path=file_path,
            thumbnail_path=thumbnail_path,
            photo_type=photo_type,
            description=description
        )
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj


# ============== Time Entry CRUD ==============

class TimeEntryCRUD:
    def get_active_for_user(self, db: Session, user_id: int) -> Optional[TimeEntry]:
        """Get currently active time entry for user (not clocked out)"""
        return db.query(TimeEntry).filter(
            TimeEntry.user_id == user_id,
            TimeEntry.clock_out == None
        ).first()
    
    def clock_in(
        self, 
        db: Session, 
        *, 
        obj_in: TimeEntryCreate, 
        user_id: int,
        technician_id: Optional[int] = None
    ) -> TimeEntry:
        # Check for existing active entry
        active = self.get_active_for_user(db, user_id)
        if active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Already clocked in to a job"
            )
        
        db_obj = TimeEntry(
            job_id=obj_in.job_id,
            user_id=user_id,
            technician_id=technician_id,
            clock_in=datetime.utcnow(),
            clock_in_latitude=obj_in.latitude,
            clock_in_longitude=obj_in.longitude,
            notes=obj_in.notes,
            is_billable=True
        )
        db.add(db_obj)
        
        # Update job status
        job = db.query(Job).get(obj_in.job_id)
        if job and job.status == JobStatus.DISPATCHED:
            job.status = JobStatus.IN_PROGRESS
            job.started_at = datetime.utcnow()
        
        db.commit()
        db.refresh(db_obj)
        return db_obj
    
    def clock_out(
        self, 
        db: Session, 
        *, 
        user_id: int,
        obj_in: TimeEntryClockOut
    ) -> TimeEntry:
        entry = self.get_active_for_user(db, user_id)
        if not entry:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No active time entry found"
            )
        
        entry.clock_out = datetime.utcnow()
        entry.clock_out_latitude = obj_in.latitude
        entry.clock_out_longitude = obj_in.longitude
        entry.notes = obj_in.notes if obj_in.notes else entry.notes
        
        # Calculate hours
        delta = entry.clock_out - entry.clock_in
        entry.hours_worked = round(delta.total_seconds() / 3600, 2)
        
        db.commit()
        db.refresh(entry)
        return entry
    
    def get_by_job(self, db: Session, job_id: int) -> List[TimeEntry]:
        return db.query(TimeEntry).filter(
            TimeEntry.job_id == job_id
        ).order_by(desc(TimeEntry.clock_in)).all()
    
    def get_by_technician(
        self, 
        db: Session, 
        technician_id: int,
        date_from: Optional[date] = None,
        date_to: Optional[date] = None
    ) -> List[TimeEntry]:
        query = db.query(TimeEntry).filter(
            TimeEntry.technician_id == technician_id
        )
        
        if date_from:
            query = query.filter(func.date(TimeEntry.clock_in) >= date_from)
        if date_to:
            query = query.filter(func.date(TimeEntry.clock_in) <= date_to)
        
        return query.order_by(desc(TimeEntry.clock_in)).all()


# ============== Notification CRUD ==============

class NotificationCRUD(BaseCRUD[Notification, NotificationCreate, Any]):
    def get_pending(self, db: Session, limit: int = 100) -> List[Notification]:
        return db.query(Notification).filter(
            Notification.status == "pending"
        ).limit(limit).all()
    
    def mark_sent(self, db: Session, notification_id: int) -> Notification:
        notification = self.get(db, notification_id)
        if notification:
            notification.status = "sent"
            notification.sent_at = datetime.utcnow()
            db.commit()
            db.refresh(notification)
        return notification
    
    def mark_delivered(self, db: Session, notification_id: int) -> Notification:
        notification = self.get(db, notification_id)
        if notification:
            notification.status = "delivered"
            notification.delivered_at = datetime.utcnow()
            db.commit()
            db.refresh(notification)
        return notification


# ============== Initialize CRUD instances ==============

user_crud = UserCRUD(User)
customer_crud = CustomerCRUD(Customer)
technician_crud = TechnicianCRUD(Technician)
job_crud = JobCRUD(Job)
equipment_crud = EquipmentCRUD(Equipment)
estimate_crud = EstimateCRUD(Estimate)
invoice_crud = InvoiceCRUD(Invoice)
part_crud = PartCRUD(Part)
truck_inventory_crud = TruckInventoryCRUD()
job_note_crud = JobNoteCRUD(JobNote)
job_photo_crud = JobPhotoCRUD()
time_entry_crud = TimeEntryCRUD()
notification_crud = NotificationCRUD(Notification)
