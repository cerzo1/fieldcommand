"""
AI Dispatch and route optimization endpoints
"""

from typing import List
from datetime import datetime, date
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_dispatcher
from app.core.crud import job_crud, technician_crud
from app.schemas.schemas import DispatchRecommendation, DispatchOptimizeRequest, DispatchOptimizeResult
from app.models.models import User, Job, Technician, JobStatus

router = APIRouter()


def calculate_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate distance between two points in miles using Haversine formula"""
    from math import radians, cos, sin, asin, sqrt
    
    # Convert decimal degrees to radians
    lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
    
    # Haversine formula
    dlon = lon2 - lon1
    dlat = lat2 - lat1
    a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
    c = 2 * asin(sqrt(a))
    
    # Radius of earth in miles
    r = 3956
    
    return c * r


@router.get("/recommendations/{job_id}", response_model=List[DispatchRecommendation])
def get_dispatch_recommendations(
    job_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_dispatcher)
):
    """Get AI recommendations for which technician should be assigned to a job"""
    job = job_crud.get_with_details(db, job_id=job_id)
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found"
        )
    
    # Get active technicians
    technicians = technician_crud.get_active(db)
    
    recommendations = []
    
    for tech in technicians:
        score = 0.0
        reasons = []
        
        # Skill matching
        has_skills = True
        if job.job_type.value == "hvac" and not tech.hvac_certified:
            has_skills = False
        elif job.job_type.value == "plumbing" and not tech.plumbing_certified:
            has_skills = False
        elif job.job_type.value == "electrical" and not tech.electrical_certified:
            has_skills = False
        
        if has_skills:
            score += 30
            reasons.append("Has required skills")
        else:
            score -= 50
            reasons.append("Missing required skills")
        
        # Proximity scoring
        distance = None
        if (tech.current_latitude and tech.current_longitude and 
            job.service_latitude and job.service_longitude):
            distance = calculate_distance(
                tech.current_latitude, tech.current_longitude,
                job.service_latitude, job.service_longitude
            )
            
            # Closer is better
            if distance < 5:
                score += 25
                reasons.append(f"Very close ({distance:.1f} miles)")
            elif distance < 15:
                score += 15
                reasons.append(f"Nearby ({distance:.1f} miles)")
            elif distance < 30:
                score += 5
                reasons.append(f"Moderate distance ({distance:.1f} miles)")
            else:
                score -= 10
                reasons.append(f"Far away ({distance:.1f} miles)")
        
        # Workload scoring
        # Get jobs assigned to tech for today
        from sqlalchemy import func
        today_jobs = db.query(Job).join(Job.technicians).filter(
            Technician.id == tech.id,
            func.date(Job.scheduled_date) == date.today()
        ).count()
        
        if today_jobs == 0:
            score += 20
            reasons.append("No jobs today - available")
        elif today_jobs < tech.max_daily_jobs / 2:
            score += 15
            reasons.append("Light workload")
        elif today_jobs < tech.max_daily_jobs:
            score += 5
            reasons.append("Moderate workload")
        else:
            score -= 20
            reasons.append("At daily capacity")
        
        # Availability within working hours
        # Simplified - assume available if less than max jobs
        
        # Normalize score to 0-100
        final_score = max(0, min(100, score + 50))
        
        recommendations.append(DispatchRecommendation(
            technician_id=tech.id,
            technician_name=f"{tech.user.first_name} {tech.user.last_name}",
            score=final_score,
            reason="; ".join(reasons),
            distance_miles=round(distance, 1) if distance else None,
            estimated_travel_time_minutes=int(distance * 3) if distance else None,  # Rough estimate: 20mph avg
            current_workload=today_jobs,
            has_required_skills=has_skills,
            has_required_parts=True  # Simplified - would check inventory
        ))
    
    # Sort by score descending
    recommendations.sort(key=lambda x: x.score, reverse=True)
    
    return recommendations[:5]  # Return top 5


@router.post("/optimize-route")
def optimize_route(
    request: DispatchOptimizeRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_dispatcher)
):
    """Optimize route for multiple jobs on a given date"""
    
    # Get jobs
    jobs = db.query(Job).filter(
        Job.id.in_(request.job_ids),
        Job.status.in_([JobStatus.SCHEDULED, JobStatus.PENDING])
    ).all()
    
    # Get available technicians
    technicians = technician_crud.get_available(db, date=datetime.combine(request.date, datetime.min.time()))
    
    results = []
    
    # Simple greedy assignment
    assigned_techs = set()
    
    for job in sorted(jobs, key=lambda j: j.priority.value if j.priority else "low"):
        best_tech = None
        best_score = -1
        
        for tech in technicians:
            if tech.id in assigned_techs:
                continue
            
            score = 0
            
            # Skill match
            if job.job_type.value == "hvac" and tech.hvac_certified:
                score += 50
            elif job.job_type.value == "plumbing" and tech.plumbing_certified:
                score += 50
            elif job.job_type.value == "electrical" and tech.electrical_certified:
                score += 50
            
            # Proximity
            if (tech.current_latitude and tech.current_longitude and 
                job.service_latitude and job.service_longitude):
                distance = calculate_distance(
                    tech.current_latitude, tech.current_longitude,
                    job.service_latitude, job.service_longitude
                )
                score += max(0, 50 - distance)
            
            if score > best_score:
                best_score = score
                best_tech = tech
        
        if best_tech:
            assigned_techs.add(best_tech.id)
            
            # Schedule time
            from datetime import time
            scheduled_time = datetime.combine(request.date, time(8, 0))
            
            results.append(DispatchOptimizeResult(
                job_id=job.id,
                technician_id=best_tech.id,
                scheduled_time=scheduled_time,
                estimated_duration=job.estimated_duration_hours or 2.0
            ))
    
    return results


@router.post("/auto-assign/{job_id}")
def auto_assign_job(
    job_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_dispatcher)
):
    """Automatically assign the best technician to a job"""
    recommendations = get_dispatch_recommendations(job_id, db, current_user)
    
    if not recommendations:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No suitable technicians found"
        )
    
    best = recommendations[0]
    
    if best.score < 50:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No suitable technician found (best score too low)"
        )
    
    # Assign technician
    from datetime import datetime
    scheduled_time = datetime.now()
    
    job = job_crud.assign_technicians(db, job_id=job_id, technician_ids=[best.technician_id])
    job = job_crud.update_status(db, job_id=job_id, status=JobStatus.DISPATCHED)
    
    return {
        "job_id": job_id,
        "assigned_technician_id": best.technician_id,
        "technician_name": best.technician_name,
        "score": best.score,
        "reason": best.reason
    }
