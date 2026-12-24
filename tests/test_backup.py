"""Tests für die Datensicherung: alles kommt wieder zurück, und kaputte Dateien richten keinen Schaden an."""

import json
import sqlite3
from contextlib import closing
from datetime import date

import pytest

import backup
import db
import demo


@pytest.fixture(scope="module")
def full(tmp_path_factory):
    """Eine Sicherung der Demo-Daten: Dort hat jede Tabelle Einträge. Nur lesen!"""
    path = tmp_path_factory.mktemp("voll") / "voll.db"
    demo.build_demo_database(path, date(2026, 12, 24))
    return backup.export_json(path, date(2026, 12, 24))


@pytest.fixture
def target(tmp_path):
    path = tmp_path / "finanzen.db"
    db.init_db(path)
    db.add_asset("Altes Konto", "Bankkonto", 77, path)
    return path


def rows(path):
    return json.loads(backup.export_json(path, date(2026, 12, 24)))["tables"]


def test_every_table_is_in_the_backup(full, target):
    """Kommt in db.py eine Tabelle dazu, muss sie auch in die Sicherung."""
    with closing(sqlite3.connect(target)) as conn:
        names = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    assert names - {"sqlite_sequence"} == set(backup.TABLES)
    assert all(json.loads(full)["tables"].values())           # die Demo füllt wirklich jede Tabelle


def test_restore_brings_everything_back(full, target):
    old = backup.restore(target, backup.parse(full.encode())["tables"])
    assert rows(target) == json.loads(full)["tables"]
    assert [a["name"] for a in db.get_assets(old)] == ["Altes Konto"]     # alter Stand aufgehoben
    db.add_asset("Neu", "Depot", 1, target)                                # neue ids kollidieren nicht


def test_old_backup_without_new_tables(target):
    content = {"app": backup.APP, "version": 1, "created": "2026-01-01", "tables": {"assets": []}}
    backup.restore(target, backup.parse(json.dumps(content).encode())["tables"])
    assert db.get_assets(target) == [] and db.get_subscriptions(target) == []


@pytest.mark.parametrize("raw", [
    b"", b"\xff\xfe\x00", b"kein json", b"[]", b"{}", b'{"app": "andere"}', b"[" * 100_000,
    b"x" * (backup.MAX_BYTES + 1),
    json.dumps({"app": backup.APP, "version": 99, "created": "2026-01-01", "tables": {}}).encode(),
    json.dumps({"app": backup.APP, "version": 1, "created": "gestern", "tables": {}}).encode(),
    json.dumps({"app": backup.APP, "version": 1, "created": "2026-01-01", "tables": {"sqlite_master": []}}).encode(),
])
def test_foreign_files_are_rejected(raw):
    with pytest.raises(backup.BackupError):
        backup.parse(raw)


def setting(key, value):
    return "settings", {"key": key, "value": json.dumps(value)}


@pytest.mark.parametrize("table, row", [
    ("assets", {"name": "A", "category": "Bankkonto", "value": "viel"}),
    ("assets", {"name": "A", "category": "Bankkonto", "value": -5}),
    ("assets", {"name": "A", "category": "Bankkonto", "value": float("nan")}),
    ("assets", {"name": "A", "category": "Bankkonto", "value": True}),
    ("assets", {"name": "A", "category": "Yacht", "value": 5}),
    ("assets", {"name": None, "category": "Bankkonto", "value": 5}),
    ("assets", {"category": "Bankkonto", "value": 5}),
    ("assets", {"name": "A", "category": "Bankkonto", "value": 5, "x) VALUES (1); DROP TABLE goal; --": 1}),
    ("assets", "kein Eintrag"),
    ("savings", {"day": "2026-02-31", "amount": 5}),
    ("savings", {"day": "20260201", "amount": 5}),
    ("wishes", {"name": "W", "price": 5, "added": "2026-01-01", "status": "vielleicht"}),
    ("goal", {"id": 2, "name": "Z", "target": 5, "monthly_rate": 1}),
    ("subscriptions", {"name": "S", "amount": 5, "cycle": "daily"}),
    setting("unbekannt", 1),
    setting("hourly_wage", "viel"),
    setting("achievements_seen", {"level": 1}),
    setting("assumptions", {"annual_return": 900}),
    setting("figure", ["x"]),
    ("settings", {"key": "hourly_wage", "value": "{"}),
    ("settings", {"key": ["liste"], "value": "1"}),
])
def test_damaged_entries_are_rejected(full, table, row):
    content = json.loads(full)
    content["tables"][table] = [row]
    with pytest.raises(backup.BackupError):
        backup.parse(json.dumps(content).encode())


def test_failed_restore_changes_nothing(target):
    """Selbst wenn parse etwas übersehen würde: Die Transaktion nimmt alles zurück."""
    before = rows(target)
    with pytest.raises(sqlite3.Error):
        backup.restore(target, {"assets": [{"name": "A", "category": "Depot", "value": -1}]})
    assert rows(target) == before
