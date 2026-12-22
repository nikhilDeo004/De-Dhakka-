from fastapi import APIRouter

from app.core.responses import ApiResponse

router = APIRouter()


@router.get("/health", response_model=ApiResponse[dict[str, str]])
async def health() -> ApiResponse[dict[str, str]]:
    return ApiResponse(message="API is healthy", data={"service": "api", "status": "ok"})
