from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI

from api_gateway.config import settings
from api_gateway.middleware.request_id import request_id_middleware
from api_gateway.routes.services import create_service_router
from api_gateway.routes.system import router as system_router


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    async with httpx.AsyncClient(timeout=10.0) as client:
        app.state.http_client = client
        yield


# Application

app = FastAPI(lifespan=lifespan, title="API Gateway", version="1.0.0")
app.middleware("http")(request_id_middleware)
app.include_router(system_router)
app.include_router(
    create_service_router("/api/users", "Users", settings.USER_SERVICE_URL)
)
app.include_router(
    create_service_router("/api/orders", "Orders", settings.ORDER_SERVICE_URL)
)
app.include_router(
    create_service_router("/api/products", "Products", settings.PRODUCT_SERVICE_URL)
)
