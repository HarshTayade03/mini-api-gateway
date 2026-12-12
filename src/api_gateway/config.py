from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# Settings


class Settings(BaseSettings):
    GATEWAY_PORT: int = Field(default=8000, ge=1, le=65535)
    ORDER_SERVICE_PORT: int = Field(default=8001, ge=1, le=65535)
    PRODUCT_SERVICE_PORT: int = Field(default=8002, ge=1, le=65535)
    USER_SERVICE_PORT: int = Field(default=8003, ge=1, le=65535)

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    @property
    def ORDER_SERVICE_URL(self) -> str:
        return f"http://localhost:{self.ORDER_SERVICE_PORT}"

    @property
    def PRODUCT_SERVICE_URL(self) -> str:
        return f"http://localhost:{self.PRODUCT_SERVICE_PORT}"

    @property
    def USER_SERVICE_URL(self) -> str:
        return f"http://localhost:{self.USER_SERVICE_PORT}"


# Shared settings

settings = Settings()
