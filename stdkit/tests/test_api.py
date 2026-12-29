from __future__ import annotations

from fastapi import APIRouter
from fastapi.testclient import TestClient

from stdkit.api import _is_loopback, create_app
from stdkit.errors import ToolError

router = APIRouter()


@router.get("/items")
def items() -> list[str]:
    return ["a"]


@router.post("/items")
def add() -> dict[str, str]:
    return {"state": "added"}


@router.get("/fail")
def fail() -> None:
    raise ToolError("Listing failed: no data.")


def client(host) -> TestClient:
    return TestClient(create_app(host, routers={"inventory": router}))


def test_router_is_mounted_under_the_versioned_prefix(host):
    assert client(host).get("/api/v1/inventory/items").json() == ["a"]


def test_interactive_docs_are_off_and_openapi_is_served(host):
    api = client(host)
    assert api.get("/docs").status_code == 404
    assert api.get("/redoc").status_code == 404
    assert api.get("/api/openapi.json").status_code == 200


def test_tool_error_is_a_4xx_with_detail(host):
    response = client(host).get("/api/v1/inventory/fail")
    assert response.status_code == 400
    assert response.json() == {"detail": "Listing failed: no data."}


def test_change_from_another_origin_is_refused(host):
    response = client(host).post(
        "/api/v1/inventory/items", headers={"Origin": "http://evil.example"}
    )
    assert response.status_code == 403


def test_change_from_the_same_origin_passes(host):
    response = client(host).post("/api/v1/inventory/items", headers={"Origin": "http://testserver"})
    assert response.status_code == 200


def test_a_header_byte_outside_utf8_is_no_crash(host):
    response = client(host).post(
        "/api/v1/inventory/items", headers={"Origin": "http://testserver", "X-Name": b"\xff"}
    )
    assert response.status_code == 200


def test_read_from_another_origin_is_not_blocked_by_the_check(host):
    response = client(host).get(
        "/api/v1/inventory/items", headers={"Origin": "http://evil.example"}
    )
    assert response.status_code == 200


def test_loopback_addresses():
    assert _is_loopback("127.0.0.1") and _is_loopback("::1") and _is_loopback("localhost")
    assert not _is_loopback("0.0.0.0") and not _is_loopback("192.168.1.2")


def test_serve_can_turn_off_the_access_log(monkeypatch):
    import uvicorn
    from fastapi import FastAPI

    from stdkit.api import serve

    seen = []
    monkeypatch.setattr(uvicorn.Server, "run", lambda self: seen.append(self.config.access_log))
    app = FastAPI()
    serve(app, port=8000)
    serve(app, port=8000, access_log=False)
    assert seen == [True, False]
