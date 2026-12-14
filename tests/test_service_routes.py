import httpx
import pytest
from fastapi.testclient import TestClient

from api_gateway.config import settings
from api_gateway.main import app
from api_gateway.services import proxy


def test_service_route_does_not_invent_missing_headers(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    forwarded_requests: list[httpx.Request] = []

    def upstream(request: httpx.Request) -> httpx.Response:
        forwarded_requests.append(request)
        return httpx.Response(status_code=204)

    async_client = httpx.AsyncClient

    def create_client(*args, **kwargs):
        return async_client(
            *args,
            transport=httpx.MockTransport(upstream),
            **kwargs,
        )

    monkeypatch.setattr(proxy.httpx, "AsyncClient", create_client)

    with TestClient(app) as client:
        response = client.get("/api/users/42")

    assert response.status_code == 204
    assert "content-type" not in response.headers
    assert "authorization" not in forwarded_requests[0].headers
    assert "content-type" not in forwarded_requests[0].headers


def test_gateway_reuses_single_http_client_across_requests(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    created_clients = 0

    def upstream(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code=200, json={"ok": True})

    async_client = httpx.AsyncClient

    def create_client(*args, **kwargs):
        nonlocal created_clients
        created_clients += 1
        return async_client(
            *args,
            transport=httpx.MockTransport(upstream),
            **kwargs,
        )

    monkeypatch.setattr(proxy.httpx, "AsyncClient", create_client)

    with TestClient(app) as client:
        client.get("/api/users/1")
        client.get("/api/orders/2")

    assert created_clients == 1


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
