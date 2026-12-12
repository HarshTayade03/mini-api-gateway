from fastapi import APIRouter

from api_gateway.config import settings

# System routes

router = APIRouter(tags=["System"])


@router.get("/")
async def root() -> dict[str, str]:
    return {"message": "Hello World"}


@router.get("/config")
async def get_config() -> dict[str, int | str]:
    return settings.model_dump() | {
        "ORDER_SERVICE_URL": settings.ORDER_SERVICE_URL,
        "PRODUCT_SERVICE_URL": settings.PRODUCT_SERVICE_URL,
        "USER_SERVICE_URL": settings.USER_SERVICE_URL,
    }
