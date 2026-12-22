from fastapi import APIRouter

from app.modules.health.router import router as health_router
from app.modules.auth.router import router as auth_router
from app.modules.members.router import router as members_router
from app.modules.push_help.router import router as push_help_router
from app.modules.garage_help.router import router as garage_help_router
from app.modules.notifications.router import router as notifications_router
from app.modules.safety.router import router as safety_router
from app.modules.admin.router import router as admin_router
from app.modules.payments.router import router as payments_router

api_router = APIRouter()
api_router.include_router(health_router, tags=["system"])
api_router.include_router(auth_router, prefix="/api/v1")
api_router.include_router(members_router, prefix="/api/v1")
api_router.include_router(push_help_router, prefix="/api/v1")
api_router.include_router(garage_help_router, prefix="/api/v1")
api_router.include_router(notifications_router, prefix="/api/v1")
api_router.include_router(safety_router, prefix="/api/v1")
api_router.include_router(admin_router, prefix="/api/v1")
api_router.include_router(payments_router, prefix="/api/v1")
