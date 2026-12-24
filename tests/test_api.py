import base64
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.db import Base, make_engine
from app.main import create_app
from app.vad import speech_segments


@pytest.fixture
def client(tmp_path: Path):
    url = f"sqlite:///{(tmp_path / 'test.db').as_posix()}"
    settings = Settings(
        database_url=url,
        jwt_secret="test-secret-" * 4,
        api_username="test",
        api_password="test-password-123",
    )
    engine = make_engine(url)
    Base.metadata.create_all(engine)
    engine.dispose()
    with TestClient(create_app(settings)) as test_client:
        yield test_client


def auth(client: TestClient) -> dict[str, str]:
    response = client.post(
        "/auth/token", data={"username": "test", "password": "test-password-123"}
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_info_health_and_models(client: TestClient) -> None:
    assert client.get("/info").status_code == 200
    assert client.get("/health").json()["status"] == "ready"
    assert client.get("/models").json()[0]["sample_rate"] == 16000


def test_real_model_and_history(client: TestClient) -> None:
    pcm = base64.b64encode(bytes(32000)).decode()
    response = client.post("/forward", json={"pcm_base64": pcm})
    assert response.status_code == 200
    assert response.json()["duration_ms"] == 1000
    assert response.json()["segments"] == []
    headers = auth(client)
    history = client.get("/history?limit=1&offset=0", headers=headers)
    assert history.json()["total"] == 1
    assert history.json()["items"][0]["id"] == response.json()["id"]
    assert client.delete("/history", headers=headers).json()["deleted"] == 1
    assert client.get("/history", headers=headers).json()["total"] == 0


def test_history_filter_and_pagination(client: TestClient) -> None:
    headers = auth(client)
    pcm = base64.b64encode(bytes(32000)).decode()
    first = client.post("/forward", json={"pcm_base64": pcm}).json()
    second = client.post("/forward", json={"pcm_base64": pcm}).json()
    params = {"model": first["model"], "limit": 1}
    for offset, prediction in enumerate([second, first]):
        page = client.get("/history", params={**params, "offset": offset}, headers=headers).json()
        assert page["total"] == 2
        assert [row["id"] for row in page["items"]] == [prediction["id"]]
    empty = client.get("/history", params={"model": "unknown"}, headers=headers).json()
    assert empty["total"] == 0
    assert empty["items"] == []


def test_validation_and_auth(client: TestClient) -> None:
    assert client.post("/forward", json={}).status_code == 422
    assert client.post("/forward", json={"pcm_base64": "!!!!"}).status_code == 400
    assert client.post("/forward", json={"pcm_base64": "YQ=="}).status_code == 400
    assert client.get("/history").status_code == 401
    assert client.delete("/history", headers={"Authorization": "Bearer invalid"}).status_code == 401
    assert (
        client.post("/auth/token", data={"username": "test", "password": "bad"}).status_code == 401
    )
    assert client.get("/history?limit=0", headers=auth(client)).status_code == 422


def test_segment_hysteresis() -> None:
    segments = speech_segments([0.01] * 2 + [0.9] * 6 + [0.01] * 6, 14 * 512, 0.5)
    assert len(segments) == 1
    assert segments[0].start_ms == 64
    assert segments[0].end_ms == 256
