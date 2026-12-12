from fastapi.testclient import TestClient

from api_gateway.main import app


def test_config_route_returns_configured_ports_and_urls() -> None:
    with TestClient(app) as client:
        response = client.get("/config")

    config = response.json()

    assert response.status_code == 200
    assert config["USER_SERVICE_URL"] == (
        f"http://localhost:{config['USER_SERVICE_PORT']}"
    )
    assert config["ORDER_SERVICE_URL"] == (
        f"http://localhost:{config['ORDER_SERVICE_PORT']}"
    )
    assert config["PRODUCT_SERVICE_URL"] == (
        f"http://localhost:{config['PRODUCT_SERVICE_PORT']}"
    )


def test_health_route_returns_ok_status() -> None:
    with TestClient(app) as client:
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}
