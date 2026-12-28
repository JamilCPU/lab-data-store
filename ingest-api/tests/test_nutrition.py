from pathlib import Path

import psycopg
import pytest
from psycopg.conninfo import make_conninfo

from ingest_api.sources import load_sources, validate_events
from ingest_api.store_migrations import ensure_roles
from ingest_api.writer import write_events

CONFIG = Path(__file__).parents[1] / "config"


@pytest.mark.integration
def test_nutrition_roundtrip(usage_db):
    from conftest import ROLE_PASSWORDS

    sources = load_sources(CONFIG / "sources.example.yaml")

    def connect(role):
        password = ROLE_PASSWORDS[role.upper() + "_PASSWORD"]
        return psycopg.connect(make_conninfo(usage_db, user=role, password=password))

    with connect("nutrition_owner") as db:
        db.execute((CONFIG / "nutrition.sql").read_text())
    ensure_roles(usage_db, sources, ROLE_PASSWORDS)
    spec = sources["nutrition"]
    payload = {
        "key": "sample",
        "revision": 1,
        "status": "planned",
        "when": "2026-01-01T12:00:00Z",
        "items": [
            {"food": "sample", "unit": "g", "quantity": 1, "nutrients": {}, "source": "unknown"}
        ],
    }
    event = {"entry_key": "sample", "revision": 1, "device": "test", "payload": payload}
    with connect("ingest") as db:
        rows = validate_events(spec, [event])
        assert write_events(db, spec, rows).inserted == 1
        assert write_events(db, spec, rows).inserted == 0
    with connect("nutrition_reader") as db:
        assert db.execute("SELECT payload FROM nutrition.events").fetchone() == (payload,)
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            db.execute("DELETE FROM nutrition.events")
