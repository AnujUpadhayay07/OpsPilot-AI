import pytest

from backend.app.monitoring import incident_store as store


@pytest.fixture
def test_incident(tmp_path, monkeypatch):
    test_database = tmp_path / "test_ops_pilot.db"

    monkeypatch.setattr(store, "DATABASE_PATH", test_database)

    store.initialize_incident_table()
    store.initialize_incident_events_table()

    incident = store.create_incident(
        fingerprint="pytest_incident_test",
        title="Automated Test Incident",
        description="Incident created for automated testing.",
        severity="warning",
        source="pytest",
        evidence=[{"test": True}]
    )

    return incident["id"]


def test_open_to_investigating(test_incident):
    incident = store.update_incident_status(
        test_incident, "investigating"
    )

    assert incident["status"] == "investigating"
    assert incident["resolved_at"] is None

    events = store.get_incident_events(test_incident)

    assert len(events) == 2
    assert events[-1]["details"] == {
        "previous_status": "open",
        "new_status": "investigating"
    }


def test_investigating_to_resolved_sets_timestamp(test_incident):
    store.update_incident_status(test_incident, "investigating")

    incident = store.update_incident_status(
        test_incident, "resolved"
    )

    assert incident["status"] == "resolved"
    assert incident["resolved_at"] is not None


def test_invalid_transition_does_not_change_incident(test_incident):
    store.update_incident_status(test_incident, "resolved")

    with pytest.raises(
        ValueError,
        match="Invalid status transition: resolved -> investigating"
    ):
        store.update_incident_status(test_incident, "investigating")

    incident = store.get_incident(test_incident)
    events = store.get_incident_events(test_incident)

    assert incident["status"] == "resolved"
    assert len(events) == 2


def test_resolved_incident_can_be_reopened(test_incident):
    store.update_incident_status(test_incident, "resolved")

    incident = store.update_incident_status(test_incident, "open")

    assert incident["status"] == "open"
    assert incident["resolved_at"] is None

    events = store.get_incident_events(test_incident)

    assert len(events) == 3
    assert events[-1]["details"] == {
        "previous_status": "resolved",
        "new_status": "open"
    }


def test_same_status_does_not_create_duplicate_event(test_incident):
    original = store.get_incident(test_incident)

    incident = store.update_incident_status(test_incident, "open")
    events = store.get_incident_events(test_incident)

    assert incident["status"] == "open"
    assert incident["updated_at"] == original["updated_at"]
    assert len(events) == 1


def test_missing_incident_returns_none():
    incident = store.update_incident_status(
        "non-existent-incident-id", "resolved"
    )

    assert incident is None
