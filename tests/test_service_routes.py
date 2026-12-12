import httpx
import pytest
from fastapi.testclient import TestClient

from api_gateway.config import settings
from api_gateway.main import app
from api_gateway.services import proxy


@pytest.mark.parametrize(
    ("route_prefix", "expected_base_url", "sample_path"),
    [
        ("/api/users", settings.USER_SERVICE_URL, "42"),
        ("/api/orders", settings.ORDER_SERVICE_URL, "101"),
        ("/api/products", settings.PRODUCT_SERVICE_URL, "sku-9"),
    ],
)
def test_service_routes_forward_to_configured_upstream(
    monkeypatch: pytest.MonkeyPatch,
    route_prefix: str,
    expected_base_url: str,
    sample_path: str,
) -> None:
    forwarded_requests: list[httpx.Request] = []

    def upstream(request: httpx.Request) -> httpx.Response:
        forwarded_requests.append(request)
        return httpx.Response(status_code=200, json={"ok": True})

    async_client = httpx.AsyncClient

    def create_client(*args, **kwargs):
        return async_client(
            *args,
            transport=httpx.MockTransport(upstream),
            **kwargs,
        )

    monkeypatch.setattr(proxy.httpx, "AsyncClient", create_client)

    with TestClient(app) as client:
        response = client.get(f"{route_prefix}/{sample_path}")

    assert response.status_code == 200
    assert response.json() == {"ok": True}
    assert len(forwarded_requests) == 1
    assert forwarded_requests[0].url == f"{expected_base_url}/{sample_path}"
