import logging
import uuid

import httpx
import pytest
from fastapi.testclient import TestClient

from api_gateway.main import app
from api_gateway.services import proxy


def test_response_generates_uuid_request_id_when_missing() -> None:
    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    request_id = response.headers.get("X-Request-ID")
    assert request_id is not None
    parsed = uuid.UUID(request_id)
    assert str(parsed) == request_id


def test_valid_request_id_is_echoed_and_forwarded_upstream(
    monkeypatch: pytest.MonkeyPatch,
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
        response = client.get(
            "/api/users/42",
            headers={"X-Request-ID": "trace-123_abc"},
        )

    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == "trace-123_abc"
    assert forwarded_requests[0].headers["x-request-id"] == "trace-123_abc"


@pytest.mark.parametrize(
    "invalid_id",
    ["bad header with spaces", "x" * 65, "bad;value"],
)
def test_invalid_request_id_is_replaced_with_fresh_uuid(invalid_id: str) -> None:
    with TestClient(app) as client:
        response = client.get("/health", headers={"X-Request-ID": invalid_id})

    assert response.status_code == 200
    returned_id = response.headers["X-Request-ID"]
    assert returned_id != invalid_id
    uuid.UUID(returned_id)


def test_request_logs_summary_without_leaking_secrets(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    def upstream(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code=200, json={"ok": True})

    async_client = httpx.AsyncClient

    def create_client(*args, **kwargs):
        return async_client(
            *args,
            transport=httpx.MockTransport(upstream),
            **kwargs,
        )

    monkeypatch.setattr(proxy.httpx, "AsyncClient", create_client)

    with (
        caplog.at_level(logging.INFO, logger="api_gateway.request"),
        TestClient(app) as client,
    ):
        response = client.get(
            "/api/orders/9?token=query-secret",
            headers={
                "X-Request-ID": "req-log-check",
                "Authorization": "Bearer super-secret-token",
            },
        )

    assert response.status_code == 200
    messages = [record.getMessage() for record in caplog.records]
    assert len(messages) == 1
    log_line = messages[0]
    assert "request_id=req-log-check" in log_line
    assert "method=GET" in log_line
    assert "path=/api/orders/9" in log_line
    assert "status=200" in log_line
    assert "duration_ms=" in log_line
    assert "super-secret-token" not in log_line
    assert "query-secret" not in log_line


def test_upstream_failure_still_returns_request_id_and_logs_status(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    def upstream(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    async_client = httpx.AsyncClient

    def create_client(*args, **kwargs):
        return async_client(
            *args,
            transport=httpx.MockTransport(upstream),
            **kwargs,
        )

    monkeypatch.setattr(proxy.httpx, "AsyncClient", create_client)

    with (
        caplog.at_level(logging.INFO, logger="api_gateway.request"),
        TestClient(app) as client,
    ):
        response = client.get(
            "/api/products/1",
            headers={"X-Request-ID": "req-err-503"},
        )

    assert response.status_code == 503
    assert response.headers["X-Request-ID"] == "req-err-503"
    assert any("status=503" in record.getMessage() for record in caplog.records)
