"""
Dashboard and analytics endpoints
"""

from datetime import date, datetime, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.core.database import get_db
from app.core.security import get_current_user, require_dispatcher
from app.core.crud import job_crud, invoice_crud
from app.schemas.schemas import DashboardStats, RevenueReport
from app.models.models import User, Job, Invoice, JobStatus, Payment

router = APIRouter()


@router.get("/stats", response_model=DashboardStats)
def get_dashboard_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get dashboard statistics"""
    today = date.today()
    today_start = datetime.combine(today, datetime.min.time())
    today_end = datetime.combine(today, datetime.max.time())
    
    # Today's jobs
    today_jobs = db.query(Job).filter(
        func.date(Job.scheduled_date) == today
    ).count()
    
    # Completed today
    completed_today = db.query(Job).filter(
        Job.status == JobStatus.COMPLETED,
        func.date(Job.completed_at) == today
    ).count()
    
    # Active technicians
    from app.models.models import Technician
    active_techs = db.query(Technician).filter(Technician.is_active == True).count()
    
    # Pending estimates
    pending_estimates = db.query(func.count(Job.id)).filter(
        Job.status == JobStatus.PENDING
    ).scalar()
    
    # Overdue invoices
    overdue_invoices = db.query(func.count(Invoice.id)).filter(
        Invoice.status != "paid",
        Invoice.due_date < datetime.now()
    ).scalar()
    
    # Today's revenue
    today_revenue = db.query(func.sum(Payment.amount)).filter(
        func.date(Payment.processed_at) == today
    ).scalar() or 0
    
    return DashboardStats(
        total_jobs_today=today_jobs,
        completed_jobs_today=completed_today,
        active_technicians=active_techs,
        pending_estimates=pending_estimates or 0,
        overdue_invoices=overdue_invoices or 0,
        today_revenue=today_revenue
    )


@router.get("/revenue")
def get_revenue_report(
    period: str = "month",  # week, month, quarter, year
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_dispatcher)
):
    """Get revenue report"""
    if not date_from:
        if period == "week":
            date_from = date.today() - timedelta(days=7)
        elif period == "month":
            date_from = date.today() - timedelta(days=30)
        elif period == "quarter":
            date_from = date.today() - timedelta(days=90)
        elif period == "year":
            date_from = date.today() - timedelta(days=365)
        else:
            date_from = date.today() - timedelta(days=30)
    
    if not date_to:
        date_to = date.today()
    
    # Get completed jobs in period
    jobs = db.query(Job).filter(
        Job.status == JobStatus.COMPLETED,
        func.date(Job.completed_at) >= date_from,
        func.date(Job.completed_at) <= date_to
    ).all()
    
    # Total revenue
    total_revenue = sum(job.final_cost or 0 for job in jobs)
    
    return {
        "period": period,
        "date_from": date_from,
        "date_to": date_to,
        "total_revenue": total_revenue,
        "total_jobs": len(jobs),
        "average_ticket": total_revenue / len(jobs) if jobs else 0
    }


@router.get("/technician-performance")
def get_technician_performance(
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_dispatcher)
):
    """Get technician performance metrics"""
    if not date_from:
        date_from = date.today() - timedelta(days=30)
    if not date_to:
        date_to = date.today()
    
    from app.models.models import Technician, User
    
    technicians = db.query(Technician).join(User).filter(
        Technician.is_active == True
    ).all()
    
    results = []
    for tech in technicians:
        jobs = db.query(Job).join(Job.technicians).filter(
            Technician.id == tech.id,
            Job.status == JobStatus.COMPLETED,
            func.date(Job.completed_at) >= date_from,
            func.date(Job.completed_at) <= date_to
        ).all()
        
        total_revenue = sum(job.final_cost or 0 for job in jobs)
        avg_ticket = total_revenue / len(jobs) if jobs else 0
        
        results.append({
            "technician_id": tech.id,
            "technician_name": f"{tech.user.first_name} {tech.user.last_name}",
            "jobs_completed": len(jobs),
            "total_revenue": total_revenue,
            "average_ticket": avg_ticket
        })
    
    return results


@router.get("/jobs-by-type")
def get_jobs_by_type(
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_dispatcher)
):
    """Get job breakdown by type"""
    if not date_from:
        date_from = date.today() - timedelta(days=30)
    if not date_to:
        date_to = date.today()
    
    results = db.query(
        Job.job_type,
        func.count(Job.id).label("count"),
        func.sum(Job.final_cost).label("revenue")
    ).filter(
        func.date(Job.created_at) >= date_from,
        func.date(Job.created_at) <= date_to
    ).group_by(Job.job_type).all()
    
    return [
        {
            "job_type": r.job_type,
            "count": r.count,
            "revenue": r.revenue or 0
        }
        for r in results
    ]


@router.get("/response-times")
def get_response_times(
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_dispatcher)
):
    """Get average response times"""
    if not date_from:
        date_from = date.today() - timedelta(days=30)
    if not date_to:
        date_to = date.today()
    
    jobs = db.query(Job).filter(
        Job.dispatched_at.isnot(None),
        func.date(Job.created_at) >= date_from,
        func.date(Job.created_at) <= date_to
    ).all()
    
    response_times = []
    for job in jobs:
        if job.dispatched_at and job.created_at:
            response_time = (job.dispatched_at - job.created_at).total_seconds() / 60
            response_times.append(response_time)
    
    if response_times:
        avg_response = sum(response_times) / len(response_times)
        return {
            "average_response_minutes": round(avg_response, 2),
            "total_jobs": len(response_times)
        }
    
    return {"average_response_minutes": 0, "total_jobs": 0}
