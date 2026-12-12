import pytest
from pydantic import ValidationError

from api_gateway.config import Settings


def test_service_urls_are_built_from_configured_ports() -> None:
    settings = Settings(
        _env_file=None,
        ORDER_SERVICE_PORT=8101,
        PRODUCT_SERVICE_PORT=8102,
        USER_SERVICE_PORT=8103,
    )

    assert settings.ORDER_SERVICE_URL == "http://localhost:8101"
    assert settings.PRODUCT_SERVICE_URL == "http://localhost:8102"
    assert settings.USER_SERVICE_URL == "http://localhost:8103"


@pytest.mark.parametrize("port", [0, 65536])
def test_service_port_outside_tcp_range_is_rejected(port: int) -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, USER_SERVICE_PORT=port)
