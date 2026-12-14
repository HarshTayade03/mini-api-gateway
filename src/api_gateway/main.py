from fastapi import FastAPI

from api_gateway.config import settings
from api_gateway.routes.services import create_service_router
from api_gateway.routes.system import router as system_router

# Application

app = FastAPI()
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
