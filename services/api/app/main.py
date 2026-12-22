from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import settings
from app.core.exception_handlers import register_exception_handlers
from app.core.responses import ApiResponse
from app.modules.realtime.router import router as realtime_router

app = FastAPI(
    title=settings.app_name,
    description="Community-first roadside assistance platform.",
    version=settings.app_version,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
register_exception_handlers(app)
app.include_router(api_router)
app.include_router(realtime_router)


@app.get("/", response_model=ApiResponse[dict[str, str]], tags=["system"])
async def root() -> ApiResponse[dict[str, str]]:
    return ApiResponse(message="Welcome to De Dhakka!", data={"service": "api", "status": "running"})
