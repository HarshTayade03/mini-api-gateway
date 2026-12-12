from fastapi import FastAPI

from api_gateway.routes.system import router as system_router
from api_gateway.routes.user_service import router as user_router

# Application

app = FastAPI()
app.include_router(system_router)
app.include_router(user_router)
