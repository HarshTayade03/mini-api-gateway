import httpx
import pytest
from fastapi.testclient import TestClient

from api_gateway.config import settings
from api_gateway.main import app
from api_gateway.services import proxy


@pytest.fixture
def install_mock_upstream(monkeypatch: pytest.MonkeyPatch):
    async_client = httpx.AsyncClient

    def install(handler):
        def create_client(*args, **kwargs):
            return async_client(
                *args,
                transport=httpx.MockTransport(handler),
                **kwargs,
            )

        monkeypatch.setattr(proxy.httpx, "AsyncClient", create_client)

    return install


def test_user_route_forwards_request_and_returns_upstream_response(
    install_mock_upstream,
) -> None:
    forwarded_requests: list[httpx.Request] = []

    def upstream(request: httpx.Request) -> httpx.Response:
        forwarded_requests.append(request)
        return httpx.Response(
            status_code=201,
            headers={"content-type": "application/json"},
            json={"id": 42},
        )

    install_mock_upstream(upstream)

    with TestClient(app) as client:
        response = client.post(
            "/api/users/42?include=orders",
            content=b'{"name":"Ada"}',
            headers={
                "content-type": "application/json",
                "authorization": "Bearer test-token",
            },
        )

    assert response.status_code == 201
    assert response.json() == {"id": 42}
    assert len(forwarded_requests) == 1

    forwarded = forwarded_requests[0]
    assert forwarded.method == "POST"
    assert forwarded.url == f"{settings.USER_SERVICE_URL}/42?include=orders"
    assert forwarded.content == b'{"name":"Ada"}'
    assert forwarded.headers["content-type"] == "application/json"
    assert forwarded.headers["authorization"] == "Bearer test-token"


def test_user_route_maps_upstream_timeout_to_gateway_timeout(
    install_mock_upstream,
) -> None:
    def upstream(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("upstream timed out", request=request)

    install_mock_upstream(upstream)

    with TestClient(app) as client:
        response = client.get("/api/users/42")

    assert response.status_code == 504
    assert response.json() == {"detail": "Microservice timeout"}


def test_user_route_maps_upstream_connection_error_to_service_unavailable(
    install_mock_upstream,
) -> None:
    def upstream(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    install_mock_upstream(upstream)

    with TestClient(app) as client:
        response = client.get("/api/users/42")

    assert response.status_code == 503
    assert response.json() == {"detail": "Microservice unavailable"}
