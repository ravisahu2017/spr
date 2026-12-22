from fastapi import APIRouter

from app.api.v1.auth import router as auth_router
from app.api.v1.approvals import router as approvals_router
from app.api.v1.collections import router as collections_router
from app.api.v1.construction import router as construction_router
from app.api.v1.contractors import router as contractors_router
from app.api.v1.dashboard import router as dashboard_router
from app.api.v1.documents import router as documents_router
from app.api.v1.faqs import router as faqs_router
from app.api.v1.health import router as health_router
from app.api.v1.inventory import router as inventory_router
from app.api.v1.masters import router as masters_router
from app.api.v1.notifications import router as notifications_router
from app.api.v1.projects import router as projects_router
from app.api.v1.sales import router as sales_router
from app.api.v1.units import router as units_router
from app.api.v1.users import router as users_router
from app.api.v1.vendors import router as vendors_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(auth_router)
api_router.include_router(users_router)
api_router.include_router(projects_router)
api_router.include_router(construction_router)
api_router.include_router(inventory_router)
api_router.include_router(contractors_router)
api_router.include_router(vendors_router)
api_router.include_router(approvals_router)
api_router.include_router(units_router)
api_router.include_router(sales_router)
api_router.include_router(collections_router)
api_router.include_router(documents_router)
api_router.include_router(faqs_router)
api_router.include_router(masters_router)
api_router.include_router(notifications_router)
api_router.include_router(dashboard_router)
