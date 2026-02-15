"""
Database models for the Contractor Automation Platform
"""

import enum
from datetime import datetime
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Float, ForeignKey, Text, Enum, Table, JSON, DECIMAL
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.core.database import Base


# Association tables
job_technicians = Table(
    'job_technicians',
    Base.metadata,
    Column('job_id', Integer, ForeignKey('jobs.id'), primary_key=True),
    Column('technician_id', Integer, ForeignKey('technicians.id'), primary_key=True)
)

estimate_line_items = Table(
    'estimate_line_items',
    Base.metadata,
    Column('estimate_id', Integer, ForeignKey('estimates.id'), primary_key=True),
    Column('line_item_id', Integer, ForeignKey('line_items.id'), primary_key=True)
)

invoice_line_items = Table(
    'invoice_line_items',
    Base.metadata,
    Column('invoice_id', Integer, ForeignKey('invoices.id'), primary_key=True),
    Column('line_item_id', Integer, ForeignKey('line_items.id'), primary_key=True)
)


class UserRole(str, enum.Enum):
    ADMIN = "admin"
    DISPATCHER = "dispatcher"
    TECHNICIAN = "technician"
    ACCOUNTANT = "accountant"
    READONLY = "readonly"


class JobType(str, enum.Enum):
    SERVICE_CALL = "service_call"
    INSTALLATION = "installation"
    MAINTENANCE = "maintenance"
    EMERGENCY = "emergency"
    INSPECTION = "inspection"


class JobStatus(str, enum.Enum):
    PENDING = "pending"
    SCHEDULED = "scheduled"
    DISPATCHED = "dispatched"
    IN_PROGRESS = "in_progress"
    ON_HOLD = "on_hold"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    INVOICED = "invoiced"


class Priority(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class EstimateStatus(str, enum.Enum):
    DRAFT = "draft"
    SENT = "sent"
    VIEWED = "viewed"
    ACCEPTED = "accepted"
    DECLINED = "declined"
    EXPIRED = "expired"
    CONVERTED = "converted"


class InvoiceStatus(str, enum.Enum):
    DRAFT = "draft"
    SENT = "sent"
    VIEWED = "viewed"
    PARTIAL = "partial"
    PAID = "paid"
    OVERDUE = "overdue"
    CANCELLED = "cancelled"


class PaymentMethod(str, enum.Enum):
    CASH = "cash"
    CHECK = "check"
    CREDIT_CARD = "credit_card"
    DEBIT_CARD = "debit_card"
    ACH = "ach"
    FINANCING = "financing"


class NotificationType(str, enum.Enum):
    APPOINTMENT_REMINDER = "appointment_reminder"
    DISPATCH_NOTIFICATION = "dispatch_notification"
    ETA_NOTIFICATION = "eta_notification"
    JOB_COMPLETE = "job_complete"
    ESTIMATE_FOLLOWUP = "estimate_followup"
    INVOICE_REMINDER = "invoice_reminder"
    MAINTENANCE_REMINDER = "maintenance_reminder"


class User(Base):
    """User model for authentication and authorization"""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    phone = Column(String(20))
    role = Column(Enum(UserRole), default=UserRole.TECHNICIAN, nullable=False)
    is_active = Column(Boolean, default=True)
    is_superuser = Column(Boolean, default=False)
    email_verified = Column(Boolean, default=False)
    phone_verified = Column(Boolean, default=False)
    last_login = Column(DateTime)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    technician_profile = relationship("Technician", back_populates="user", uselist=False)
    created_jobs = relationship("Job", back_populates="creator")
    notifications = relationship("Notification", back_populates="user")
    time_entries = relationship("TimeEntry", back_populates="user")


class Customer(Base):
    """Customer model"""
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, index=True)
    company_name = Column(String(255))
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    email = Column(String(255), index=True)
    phone = Column(String(20), nullable=False)
    mobile_phone = Column(String(20))
    work_phone = Column(String(20))
    
    # Address
    address = Column(String(255))
    city = Column(String(100))
    state = Column(String(50))
    zip_code = Column(String(20))
    country = Column(String(100), default="USA")
    latitude = Column(Float)
    longitude = Column(Float)
    
    # Preferences
    preferred_contact_method = Column(String(20), default="phone")
    notes = Column(Text)
    
    # Billing
    tax_exempt = Column(Boolean, default=False)
    billing_address = Column(String(255))
    billing_city = Column(String(100))
    billing_state = Column(String(50))
    billing_zip = Column(String(20))
    
    # QuickBooks sync
    quickbooks_id = Column(String(100))
    
    # Metadata
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    jobs = relationship("Job", back_populates="customer")
    equipment = relationship("Equipment", back_populates="customer")
    estimates = relationship("Estimate", back_populates="customer")
    invoices = relationship("Invoice", back_populates="customer")
    contacts = relationship("CustomerContact", back_populates="customer")


class CustomerContact(Base):
    """Additional contacts for a customer"""
    __tablename__ = "customer_contacts"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False)
    name = Column(String(200), nullable=False)
    relationship = Column(String(50))  # spouse, property manager, etc.
    phone = Column(String(20))
    email = Column(String(255))
    is_primary = Column(Boolean, default=False)
    
    customer = relationship("Customer", back_populates="contacts")


class Technician(Base):
    """Technician profile with skills and certifications"""
    __tablename__ = "technicians"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True)
    
    # Skills
    hvac_certified = Column(Boolean, default=False)
    plumbing_certified = Column(Boolean, default=False)
    electrical_certified = Column(Boolean, default=False)
    
    # Certifications
    epa_certification = Column(String(50))  # EPA 608 Type I, II, III, Universal
    licenses = Column(JSON)  # Array of license numbers and states
    certifications = Column(JSON)  # Array of certification names
    
    # Location
    current_latitude = Column(Float)
    current_longitude = Column(Float)
    location_updated_at = Column(DateTime)
    
    # Work settings
    hourly_rate = Column(DECIMAL(10, 2))
    commission_rate = Column(DECIMAL(5, 2))  # Percentage
    is_active = Column(Boolean, default=True)
    max_daily_jobs = Column(Integer, default=6)
    work_start_time = Column(String(5), default="08:00")  # 24-hour format
    work_end_time = Column(String(5), default="17:00")
    
    # Metadata
    hire_date = Column(DateTime)
    notes = Column(Text)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    user = relationship("User", back_populates="technician_profile")
    jobs = relationship("Job", secondary=job_technicians, back_populates="technicians")
    time_entries = relationship("TimeEntry", back_populates="technician")
    truck_inventory = relationship("TruckInventory", back_populates="technician")


class Job(Base):
    """Job/Work order model"""
    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True, index=True)
    job_number = Column(String(50), unique=True, index=True)
    
    # Relationships
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Job details
    job_type = Column(Enum(JobType), nullable=False)
    status = Column(Enum(JobStatus), default=JobStatus.PENDING)
    priority = Column(Enum(Priority), default=Priority.MEDIUM)
    
    # Description
    title = Column(String(255), nullable=False)
    description = Column(Text)
    special_instructions = Column(Text)
    
    # Scheduling
    scheduled_date = Column(DateTime)
    scheduled_start = Column(DateTime)
    scheduled_end = Column(DateTime)
    estimated_duration_hours = Column(Float)
    
    # Actual timing
    dispatched_at = Column(DateTime)
    started_at = Column(DateTime)
    completed_at = Column(DateTime)
    
    # Location (may differ from customer address)
    service_address = Column(String(255))
    service_city = Column(String(100))
    service_state = Column(String(50))
    service_zip = Column(String(20))
    service_latitude = Column(Float)
    service_longitude = Column(Float)
    
    # Equipment
    equipment_id = Column(Integer, ForeignKey("equipment.id"))
    
    # Financial
    estimated_cost = Column(DECIMAL(10, 2))
    final_cost = Column(DECIMAL(10, 2))
    flat_rate = Column(Boolean, default=False)
    
    # Communication
    customer_notified = Column(Boolean, default=False)
    reminder_sent = Column(Boolean, default=False)
    
    # Source
    source = Column(String(50))  # phone, web, referral, etc.
    referral_source = Column(String(100))
    
    # Related records
    estimate_id = Column(Integer, ForeignKey("estimates.id"))
    invoice_id = Column(Integer, ForeignKey("invoices.id"))
    
    # Dispatch score (AI-assigned)
    dispatch_score = Column(Float)
    
    # Metadata
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    customer = relationship("Customer", back_populates="jobs")
    creator = relationship("User", back_populates="created_jobs")
    technicians = relationship("Technician", secondary=job_technicians, back_populates="jobs")
    equipment = relationship("Equipment", back_populates="jobs")
    estimate = relationship("Estimate", back_populates="jobs")
    invoice = relationship("Invoice", back_populates="job")
    notes = relationship("JobNote", back_populates="job")
    photos = relationship("JobPhoto", back_populates="job")
    parts_used = relationship("PartsUsed", back_populates="job")
    time_entries = relationship("TimeEntry", back_populates="job")


class Equipment(Base):
    """Equipment/asset model for customer equipment"""
    __tablename__ = "equipment"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False)
    
    # Equipment details
    equipment_type = Column(String(100), nullable=False)  # Furnace, AC, Water Heater, etc.
    manufacturer = Column(String(100))
    model_number = Column(String(100))
    serial_number = Column(String(100))
    
    # Specifications
    capacity = Column(String(50))  # BTU, tons, gallons, etc.
    fuel_type = Column(String(50))  # gas, electric, oil, etc.
    age_years = Column(Integer)
    
    # Installation
    install_date = Column(DateTime)
    install_company = Column(String(200))
    warranty_expiration = Column(DateTime)
    
    # Location
    location = Column(String(100))  # basement, attic, garage, etc.
    
    # Maintenance
    last_service_date = Column(DateTime)
    next_service_date = Column(DateTime)
    service_frequency_months = Column(Integer, default=12)
    
    # Status
    is_active = Column(Boolean, default=True)
    notes = Column(Text)
    
    # Metadata
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    customer = relationship("Customer", back_populates="equipment")
    jobs = relationship("Job", back_populates="equipment")


class Estimate(Base):
    """Estimate/Quote model"""
    __tablename__ = "estimates"

    id = Column(Integer, primary_key=True, index=True)
    estimate_number = Column(String(50), unique=True, index=True)
    
    # Relationships
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Details
    title = Column(String(255), nullable=False)
    description = Column(Text)
    
    # Pricing
    subtotal = Column(DECIMAL(10, 2), default=0)
    tax_amount = Column(DECIMAL(10, 2), default=0)
    total_amount = Column(DECIMAL(10, 2), default=0)
    
    # Options
    pricing_type = Column(String(20), default="flat_rate")  # flat_rate, t_and_m
    valid_until = Column(DateTime)
    
    # Status
    status = Column(Enum(EstimateStatus), default=EstimateStatus.DRAFT)
    
    # Signature
    customer_signature = Column(Text)  # Base64 encoded signature image
    signed_at = Column(DateTime)
    signed_by = Column(String(200))
    
    # Communication
    sent_at = Column(DateTime)
    viewed_at = Column(DateTime)
    
    # Metadata
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    customer = relationship("Customer", back_populates="estimates")
    line_items = relationship("LineItem", secondary=estimate_line_items)
    jobs = relationship("Job", back_populates="estimate")


class Invoice(Base):
    """Invoice model"""
    __tablename__ = "invoices"

    id = Column(Integer, primary_key=True, index=True)
    invoice_number = Column(String(50), unique=True, index=True)
    
    # Relationships
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False)
    job_id = Column(Integer, ForeignKey("jobs.id"))
    
    # Details
    title = Column(String(255), nullable=False)
    description = Column(Text)
    
    # Pricing
    subtotal = Column(DECIMAL(10, 2), default=0)
    tax_rate = Column(DECIMAL(5, 2), default=0)
    tax_amount = Column(DECIMAL(10, 2), default=0)
    total_amount = Column(DECIMAL(10, 2), default=0)
    amount_paid = Column(DECIMAL(10, 2), default=0)
    balance_due = Column(DECIMAL(10, 2), default=0)
    
    # Status
    status = Column(Enum(InvoiceStatus), default=InvoiceStatus.DRAFT)
    
    # Dates
    invoice_date = Column(DateTime, default=func.now())
    due_date = Column(DateTime)
    paid_at = Column(DateTime)
    sent_at = Column(DateTime)
    viewed_at = Column(DateTime)
    
    # QuickBooks sync
    quickbooks_id = Column(String(100))
    
    # Metadata
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    customer = relationship("Customer", back_populates="invoices")
    job = relationship("Job", back_populates="invoice")
    line_items = relationship("LineItem", secondary=invoice_line_items)
    payments = relationship("Payment", back_populates="invoice")


class LineItem(Base):
    """Line items for estimates and invoices"""
    __tablename__ = "line_items"

    id = Column(Integer, primary_key=True, index=True)
    
    # Item details
    item_type = Column(String(20))  # labor, material, service, part
    description = Column(String(500), nullable=False)
    
    # Quantity and pricing
    quantity = Column(Float, default=1)
    unit = Column(String(20))  # hour, each, ft, etc.
    unit_price = Column(DECIMAL(10, 2), default=0)
    total_price = Column(DECIMAL(10, 2), default=0)
    
    # Part reference
    part_id = Column(Integer, ForeignKey("parts.id"))
    
    # Tax
    taxable = Column(Boolean, default=True)
    
    created_at = Column(DateTime, default=func.now())


class Payment(Base):
    """Payment records"""
    __tablename__ = "payments"

    id = Column(Integer, primary_key=True, index=True)
    invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=False)
    
    # Payment details
    amount = Column(DECIMAL(10, 2), nullable=False)
    payment_method = Column(Enum(PaymentMethod), nullable=False)
    
    # Transaction info
    transaction_id = Column(String(100))
    check_number = Column(String(50))
    notes = Column(Text)
    
    # Processor info
    processed_by = Column(Integer, ForeignKey("users.id"))
    processed_at = Column(DateTime, default=func.now())
    
    # Metadata
    created_at = Column(DateTime, default=func.now())
    
    # Relationships
    invoice = relationship("Invoice", back_populates="payments")


class Part(Base):
    """Parts/inventory catalog"""
    __tablename__ = "parts"

    id = Column(Integer, primary_key=True, index=True)
    
    # Part details
    sku = Column(String(100), unique=True, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    category = Column(String(100))
    
    # Pricing
    cost_price = Column(DECIMAL(10, 2))
    retail_price = Column(DECIMAL(10, 2))
    
    # Specifications
    manufacturer = Column(String(100))
    manufacturer_part_number = Column(String(100))
    upc = Column(String(50))
    
    # Classification
    applicable_equipment_types = Column(JSON)  # ["furnace", "ac", "water_heater"]
    trade_type = Column(String(20))  # hvac, plumbing, electrical
    
    # Inventory
    is_inventory_item = Column(Boolean, default=True)
    reorder_point = Column(Integer, default=5)
    
    # Metadata
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    truck_inventories = relationship("TruckInventory", back_populates="part")
    parts_used = relationship("PartsUsed", back_populates="part")


class TruckInventory(Base):
    """Parts inventory on each technician's truck"""
    __tablename__ = "truck_inventory"

    id = Column(Integer, primary_key=True, index=True)
    technician_id = Column(Integer, ForeignKey("technicians.id"), nullable=False)
    part_id = Column(Integer, ForeignKey("parts.id"), nullable=False)
    
    # Quantity
    quantity = Column(Integer, default=0)
    min_quantity = Column(Integer, default=1)
    max_quantity = Column(Integer, default=10)
    
    # Metadata
    last_restocked = Column(DateTime)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    technician = relationship("Technician", back_populates="truck_inventory")
    part = relationship("Part", back_populates="truck_inventories")


class PartsUsed(Base):
    """Parts used on a job"""
    __tablename__ = "parts_used"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("jobs.id"), nullable=False)
    part_id = Column(Integer, ForeignKey("parts.id"), nullable=False)
    
    # Usage details
    quantity = Column(Integer, default=1)
    unit_cost = Column(DECIMAL(10, 2))
    unit_price = Column(DECIMAL(10, 2))
    
    # Relationships
    job = relationship("Job", back_populates="parts_used")
    part = relationship("Part", back_populates="parts_used")


class JobNote(Base):
    """Notes added to jobs"""
    __tablename__ = "job_notes"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("jobs.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"))
    
    # Note content
    note_type = Column(String(50), default="general")  # general, diagnosis, resolution, customer
    content = Column(Text, nullable=False)
    is_private = Column(Boolean, default=False)  # Internal notes not visible to customer
    
    # Metadata
    created_at = Column(DateTime, default=func.now())
    
    # Relationships
    job = relationship("Job", back_populates="notes")


class JobPhoto(Base):
    """Photos attached to jobs"""
    __tablename__ = "job_photos"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("jobs.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"))
    
    # Photo details
    photo_type = Column(String(50), default="general")  # before, after, equipment, issue
    file_path = Column(String(500), nullable=False)
    thumbnail_path = Column(String(500))
    description = Column(Text)
    
    # Metadata
    uploaded_at = Column(DateTime, default=func.now())
    
    # Relationships
    job = relationship("Job", back_populates="photos")


class TimeEntry(Base):
    """Time tracking for technicians on jobs"""
    __tablename__ = "time_entries"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("jobs.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    technician_id = Column(Integer, ForeignKey("technicians.id"))
    
    # Time tracking
    clock_in = Column(DateTime, nullable=False)
    clock_out = Column(DateTime)
    
    # Location
    clock_in_latitude = Column(Float)
    clock_in_longitude = Column(Float)
    clock_out_latitude = Column(Float)
    clock_out_longitude = Column(Float)
    
    # Calculated
    hours_worked = Column(Float)
    is_billable = Column(Boolean, default=True)
    
    # Notes
    notes = Column(Text)
    
    # Metadata
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    job = relationship("Job", back_populates="time_entries")
    user = relationship("User", back_populates="time_entries")
    technician = relationship("Technician", back_populates="time_entries")


class Notification(Base):
    """Notification log"""
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    
    # Notification details
    notification_type = Column(Enum(NotificationType), nullable=False)
    channel = Column(String(20))  # sms, email, push
    recipient = Column(String(255), nullable=False)
    
    # Content
    subject = Column(String(255))
    content = Column(Text)
    
    # Status
    status = Column(String(20), default="pending")  # pending, sent, failed, delivered
    sent_at = Column(DateTime)
    delivered_at = Column(DateTime)
    error_message = Column(Text)
    
    # Related record
    related_record_type = Column(String(50))  # job, estimate, invoice
    related_record_id = Column(Integer)
    
    # Metadata
    created_at = Column(DateTime, default=func.now())
    
    # Relationships
    user = relationship("User", back_populates="notifications")


class Setting(Base):
    """Application settings"""
    __tablename__ = "settings"

    id = Column(Integer, primary_key=True, index=True)
    key = Column(String(100), unique=True, nullable=False)
    value = Column(Text)
    data_type = Column(String(20), default="string")  # string, int, float, bool, json
    description = Column(String(500))
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
