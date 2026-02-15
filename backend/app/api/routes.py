"""
API Router - Combines all API routes
"""

from fastapi import APIRouter

from app.api.endpoints import auth, users, customers, technicians, jobs, \\
    equipment, estimates, invoices, parts, dashboard, dispatch, mobile

api_router = APIRouter()

# Include all endpoint routers
api_router.include_router(auth.router, prefix="/auth", tags=["authentication"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(customers.router, prefix="/customers", tags=["customers"])
api_router.include_router(technicians.router, prefix="/technicians", tags=["technicians"])
api_router.include_router(jobs.router, prefix="/jobs", tags=["jobs"])
api_router.include_router(equipment.router, prefix="/equipment", tags=["equipment"])
api_router.include_router(estimates.router, prefix="/estimates", tags=["estimates"])
api_router.include_router(invoices.router, prefix="/invoices", tags=["invoices"])
api_router.include_router(parts.router, prefix="/parts", tags=["parts"])
api_router.include_router(dashboard.router, prefix="/dashboard", tags=["dashboard"])
api_router.include_router(dispatch.router, prefix="/dispatch", tags=["dispatch"])
api_router.include_router(mobile.router, prefix="/mobile", tags=["mobile"])
