import json

from fastapi.testclient import TestClient

from app.api.response import APIResponse
from app.main import app


client = TestClient(app)


def test_defaults_match_javascript_class() -> None:
    assert APIResponse().model_dump() == {
        "status": False,
        "code": 400,
        "message": "",
        "data": None,
    }


def test_success() -> None:
    response = APIResponse.success(
        data={"id": 1},
        message="Created.",
    )

    assert response.status is True
    assert response.code == 200
    assert response.message == "Created."
    assert response.data == {"id": 1}


def test_error() -> None:
    response = APIResponse.error(
        code=404,
        message="Not found.",
    )

    assert response.status is False
    assert response.code == 404
    assert response.message == "Not found."
    assert response.data is None


def test_to_json_response_uses_code_as_http_status() -> None:
    json_response = APIResponse.error(
        code=503,
        message="Unavailable.",
    ).to_json_response()

    assert json_response.status_code == 503
    assert json.loads(json_response.body) == {
        "status": False,
        "code": 503,
        "message": "Unavailable.",
        "data": None,
    }


def test_unknown_route_uses_envelope() -> None:
    response = client.get("/does-not-exist")

    assert response.status_code == 404
    assert response.json() == {
        "status": False,
        "code": 404,
        "message": "Not Found",
        "data": None,
    }
