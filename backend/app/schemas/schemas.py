"""
Pydantic schemas for request/response validation
"""

from datetime import datetime, date
from decimal import Decimal
from typing import Optional, List
from pydantic import BaseModel, EmailStr, Field, ConfigDict

from app.models.models import (
    UserRole, JobType, JobStatus, Priority, EstimateStatus, 
    InvoiceStatus, PaymentMethod, NotificationType
)


# ============== User Schemas ==============

class UserBase(BaseModel):
    email: EmailStr
    first_name: str
    last_name: str
    phone: Optional[str] = None
    role: UserRole = UserRole.TECHNICIAN


class UserCreate(UserBase):
    password: str = Field(..., min_length=8)


class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    phone: Optional[str] = None
    role: Optional[UserRole] = None
    is_active: Optional[bool] = None


class User(UserBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    is_active: bool
    email_verified: bool
    last_login: Optional[datetime] = None
    created_at: datetime


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class TokenPayload(BaseModel):
    sub: Optional[int] = None


# ============== Customer Schemas ==============

class CustomerBase(BaseModel):
    company_name: Optional[str] = None
    first_name: str
    last_name: str
    email: Optional[EmailStr] = None
    phone: str
    mobile_phone: Optional[str] = None
    work_phone: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    zip_code: Optional[str] = None
    preferred_contact_method: str = "phone"
    notes: Optional[str] = None


class CustomerCreate(CustomerBase):
    pass


class CustomerUpdate(BaseModel):
    company_name: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    mobile_phone: Optional[str] = None
    work_phone: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    zip_code: Optional[str] = None
    preferred_contact_method: Optional[str] = None
    notes: Optional[str] = None
    tax_exempt: Optional[bool] = None


class Customer(CustomerBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    tax_exempt: bool
    created_at: datetime
    updated_at: datetime


class CustomerList(BaseModel):
    id: int
    first_name: str
    last_name: str
    company_name: Optional[str]
    phone: str
    email: Optional[str]
    city: Optional[str]


# ============== Technician Schemas ==============

class TechnicianBase(BaseModel):
    hvac_certified: bool = False
    plumbing_certified: bool = False
    electrical_certified: bool = False
    hourly_rate: Optional[Decimal] = None
    max_daily_jobs: int = 6
    work_start_time: str = "08:00"
    work_end_time: str = "17:00"


class TechnicianCreate(TechnicianBase):
    user_id: int


class TechnicianUpdate(BaseModel):
    hvac_certified: Optional[bool] = None
    plumbing_certified: Optional[bool] = None
    electrical_certified: Optional[bool] = None
    hourly_rate: Optional[Decimal] = None
    commission_rate: Optional[Decimal] = None
    max_daily_jobs: Optional[int] = None
    work_start_time: Optional[str] = None
    work_end_time: Optional[str] = None
    is_active: Optional[bool] = None


class Technician(TechnicianBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    user_id: int
    current_latitude: Optional[float] = None
    current_longitude: Optional[float] = None
    is_active: bool
    user: User


class TechnicianLocationUpdate(BaseModel):
    latitude: float
    longitude: float


class TechnicianWithSchedule(Technician):
    today_jobs: List['JobList'] = []


# ============== Job Schemas ==============

class JobBase(BaseModel):
    job_type: JobType
    priority: Priority = Priority.MEDIUM
    title: str
    description: Optional[str] = None
    special_instructions: Optional[str] = None
    scheduled_date: Optional[datetime] = None
    estimated_duration_hours: Optional[float] = None
    service_address: Optional[str] = None
    service_city: Optional[str] = None
    service_state: Optional[str] = None
    service_zip: Optional[str] = None


class JobCreate(JobBase):
    customer_id: int
    technician_ids: Optional[List[int]] = []
    equipment_id: Optional[int] = None


class JobUpdate(BaseModel):
    job_type: Optional[JobType] = None
    status: Optional[JobStatus] = None
    priority: Optional[Priority] = None
    title: Optional[str] = None
    description: Optional[str] = None
    special_instructions: Optional[str] = None
    scheduled_date: Optional[datetime] = None
    scheduled_start: Optional[datetime] = None
    scheduled_end: Optional[datetime] = None
    estimated_duration_hours: Optional[float] = None
    service_address: Optional[str] = None
    service_city: Optional[str] = None
    service_state: Optional[str] = None
    service_zip: Optional[str] = None
    technician_ids: Optional[List[int]] = None
    equipment_id: Optional[int] = None


class JobStatusUpdate(BaseModel):
    status: JobStatus
    notes: Optional[str] = None


class JobDispatch(BaseModel):
    technician_ids: List[int]
    scheduled_date: datetime
    notes: Optional[str] = None


class Job(JobBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    job_number: str
    customer_id: int
    status: JobStatus
    created_by: int
    dispatched_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    estimated_cost: Optional[Decimal] = None
    final_cost: Optional[Decimal] = None
    customer: Customer
    technicians: List[Technician] = []
    created_at: datetime
    updated_at: datetime


class JobList(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    job_number: str
    title: str
    job_type: JobType
    status: JobStatus
    priority: Priority
    scheduled_date: Optional[datetime]
    customer: CustomerList
    technicians: List[Technician] = []


class JobDetail(Job):
    equipment: Optional['Equipment'] = None
    notes: List['JobNote'] = []
    photos: List['JobPhoto'] = []
    time_entries: List['TimeEntry'] = []


# ============== Equipment Schemas ==============

class EquipmentBase(BaseModel):
    equipment_type: str
    manufacturer: Optional[str] = None
    model_number: Optional[str] = None
    serial_number: Optional[str] = None
    capacity: Optional[str] = None
    fuel_type: Optional[str] = None
    age_years: Optional[int] = None
    install_date: Optional[datetime] = None
    location: Optional[str] = None
    service_frequency_months: int = 12
    notes: Optional[str] = None


class EquipmentCreate(EquipmentBase):
    customer_id: int


class EquipmentUpdate(BaseModel):
    equipment_type: Optional[str] = None
    manufacturer: Optional[str] = None
    model_number: Optional[str] = None
    serial_number: Optional[str] = None
    capacity: Optional[str] = None
    fuel_type: Optional[str] = None
    age_years: Optional[int] = None
    install_date: Optional[datetime] = None
    location: Optional[str] = None
    service_frequency_months: Optional[int] = None
    is_active: Optional[bool] = None
    notes: Optional[str] = None


class Equipment(EquipmentBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    customer_id: int
    last_service_date: Optional[datetime] = None
    next_service_date: Optional[datetime] = None
    is_active: bool
    created_at: datetime
    updated_at: datetime


# ============== Estimate Schemas ==============

class LineItemBase(BaseModel):
    item_type: str
    description: str
    quantity: float = 1
    unit: str = "each"
    unit_price: Decimal
    taxable: bool = True


class LineItemCreate(LineItemBase):
    pass


class LineItem(LineItemBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    total_price: Decimal
    part_id: Optional[int] = None


class EstimateBase(BaseModel):
    title: str
    description: Optional[str] = None
    pricing_type: str = "flat_rate"
    valid_until: Optional[datetime] = None


class EstimateCreate(EstimateBase):
    customer_id: int
    line_items: List[LineItemCreate]


class EstimateUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    pricing_type: Optional[str] = None
    valid_until: Optional[datetime] = None
    line_items: Optional[List[LineItemCreate]] = None


class Estimate(EstimateBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    estimate_number: str
    customer_id: int
    status: EstimateStatus
    subtotal: Decimal
    tax_amount: Decimal
    total_amount: Decimal
    customer: Customer
    line_items: List[LineItem]
    created_at: datetime
    updated_at: datetime


# ============== Invoice Schemas ==============

class InvoiceBase(BaseModel):
    title: str
    description: Optional[str] = None
    due_date: Optional[datetime] = None


class InvoiceCreate(InvoiceBase):
    customer_id: int
    job_id: Optional[int] = None
    line_items: List[LineItemCreate]


class InvoiceUpdate(BaseModel):
    status: Optional[InvoiceStatus] = None
    due_date: Optional[datetime] = None


class Invoice(InvoiceBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    invoice_number: str
    customer_id: int
    job_id: Optional[int] = None
    status: InvoiceStatus
    subtotal: Decimal
    tax_rate: Decimal
    tax_amount: Decimal
    total_amount: Decimal
    amount_paid: Decimal
    balance_due: Decimal
    invoice_date: datetime
    paid_at: Optional[datetime] = None
    customer: Customer
    line_items: List[LineItem]
    created_at: datetime
    updated_at: datetime


class PaymentCreate(BaseModel):
    invoice_id: int
    amount: Decimal
    payment_method: PaymentMethod
    check_number: Optional[str] = None
    notes: Optional[str] = None


class Payment(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    invoice_id: int
    amount: Decimal
    payment_method: PaymentMethod
    transaction_id: Optional[str] = None
    check_number: Optional[str] = None
    processed_at: datetime


# ============== Part/Inventory Schemas ==============

class PartBase(BaseModel):
    sku: str
    name: str
    description: Optional[str] = None
    category: Optional[str] = None
    cost_price: Optional[Decimal] = None
    retail_price: Optional[Decimal] = None
    manufacturer: Optional[str] = None
    manufacturer_part_number: Optional[str] = None
    trade_type: Optional[str] = None


class PartCreate(PartBase):
    pass


class PartUpdate(BaseModel):
    sku: Optional[str] = None
    name: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    cost_price: Optional[Decimal] = None
    retail_price: Optional[Decimal] = None
    manufacturer: Optional[str] = None
    manufacturer_part_number: Optional[str] = None
    trade_type: Optional[str] = None
    reorder_point: Optional[int] = None
    is_active: Optional[bool] = None


class Part(PartBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    is_inventory_item: bool
    reorder_point: int
    is_active: bool
    created_at: datetime
    updated_at: datetime


class TruckInventoryItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    technician_id: int
    part_id: int
    part: Part
    quantity: int
    min_quantity: int
    max_quantity: int


class PartsUsedCreate(BaseModel):
    part_id: int
    quantity: int
    unit_price: Decimal


class PartsUsed(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    job_id: int
    part_id: int
    part: Part
    quantity: int
    unit_price: Decimal


# ============== Job Notes & Photos ==============

class JobNoteCreate(BaseModel):
    note_type: str = "general"
    content: str
    is_private: bool = False


class JobNote(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    job_id: int
    user_id: Optional[int] = None
    note_type: str
    content: str
    is_private: bool
    created_at: datetime


class JobPhotoCreate(BaseModel):
    photo_type: str = "general"
    description: Optional[str] = None


class JobPhoto(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    job_id: int
    user_id: Optional[int] = None
    photo_type: str
    file_path: str
    thumbnail_path: Optional[str] = None
    description: Optional[str] = None
    uploaded_at: datetime


# ============== Time Entry ==============

class TimeEntryCreate(BaseModel):
    job_id: int
    notes: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None


class TimeEntryClockOut(BaseModel):
    notes: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None


class TimeEntry(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    job_id: int
    user_id: int
    clock_in: datetime
    clock_out: Optional[datetime] = None
    hours_worked: Optional[float] = None
    is_billable: bool
    notes: Optional[str] = None


# ============== AI Dispatch ==============

class DispatchRecommendation(BaseModel):
    technician_id: int
    technician_name: str
    score: float
    reason: str
    distance_miles: Optional[float] = None
    estimated_travel_time_minutes: Optional[int] = None
    current_workload: int
    has_required_skills: bool
    has_required_parts: bool


class DispatchOptimizeRequest(BaseModel):
    job_ids: List[int]
    date: date


class DispatchOptimizeResult(BaseModel):
    job_id: int
    technician_id: int
    scheduled_time: datetime
    estimated_duration: float


# ============== Notification ==============

class NotificationCreate(BaseModel):
    notification_type: NotificationType
    channel: str  # sms, email
    recipient: str
    subject: Optional[str] = None
    content: str
    related_record_type: Optional[str] = None
    related_record_id: Optional[int] = None


class Notification(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    notification_type: NotificationType
    channel: str
    recipient: str
    subject: Optional[str] = None
    content: str
    status: str
    sent_at: Optional[datetime] = None
    created_at: datetime


# ============== Dashboard & Reports ==============

class DashboardStats(BaseModel):
    total_jobs_today: int
    completed_jobs_today: int
    active_technicians: int
    pending_estimates: int
    overdue_invoices: int
    today_revenue: Decimal


class TechnicianPerformance(BaseModel):
    technician_id: int
    technician_name: str
    jobs_completed: int
    total_revenue: Decimal
    average_ticket: Decimal
    callback_rate: float
    customer_rating: float


class RevenueReport(BaseModel):
    period: str
    total_revenue: Decimal
    total_jobs: int
    average_ticket: Decimal
    by_job_type: dict
    by_technician: List[TechnicianPerformance]


# ============== Search & Filters ==============

class JobFilter(BaseModel):
    status: Optional[JobStatus] = None
    job_type: Optional[JobType] = None
    priority: Optional[Priority] = None
    customer_id: Optional[int] = None
    technician_id: Optional[int] = None
    date_from: Optional[date] = None
    date_to: Optional[date] = None
    search: Optional[str] = None


class PaginatedResponse(BaseModel):
    items: list
    total: int
    page: int
    per_page: int
    total_pages: int
