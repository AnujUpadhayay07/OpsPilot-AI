import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.monitoring import incident_store as store


@pytest.fixture
def api_client(tmp_path, monkeypatch):
    test_database = tmp_path / "test_api.db"

    monkeypatch.setattr(store, "DATABASE_PATH", test_database)

    store.initialize_incident_table()
    store.initialize_incident_events_table()

    # Do not use the context manager here.
    # This keeps the application's background lifespan inactive.
    return TestClient(app)


@pytest.fixture
def api_incident(api_client):
    incident = store.create_incident(
        fingerprint="api_test_incident",
        title="API Test Incident",
        description="Incident created for API testing.",
        severity="warning",
        source="pytest",
        evidence=[{"test": True}]
    )

    return incident["id"]


def test_api_accepts_valid_status_transition(api_client, api_incident):
    response = api_client.patch(
        f"/api/v1/incidents/{api_incident}/status",
        json={"status": "investigating"}
    )

    assert response.status_code == 200
    assert response.json()["incident"]["status"] == "investigating"


def test_api_rejects_invalid_transition(api_client, api_incident):
    api_client.patch(
        f"/api/v1/incidents/{api_incident}/status",
        json={"status": "resolved"}
    )

    response = api_client.patch(
        f"/api/v1/incidents/{api_incident}/status",
        json={"status": "investigating"}
    )

    assert response.status_code == 409
    assert response.json()["detail"] == (
        "Invalid status transition: resolved -> investigating"
    )


def test_api_returns_404_for_missing_incident(api_client):
    response = api_client.patch(
        "/api/v1/incidents/non-existent-id/status",
        json={"status": "resolved"}
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Incident not found"


def test_api_returns_422_for_unsupported_status(api_client, api_incident):
    response = api_client.patch(
        f"/api/v1/incidents/{api_incident}/status",
        json={"status": "closed"}
    )

    assert response.status_code == 422


def test_api_does_not_create_event_for_invalid_transition(
    api_client, api_incident
):
    api_client.patch(
        f"/api/v1/incidents/{api_incident}/status",
        json={"status": "resolved"}
    )

    response = api_client.patch(
        f"/api/v1/incidents/{api_incident}/status",
        json={"status": "investigating"}
    )

    events = store.get_incident_events(api_incident)

    assert response.status_code == 409
    assert len(events) == 2
