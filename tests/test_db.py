"""Tests für die Datenbank. Jeder Test bekommt eine eigene, leere Datenbank (tmp_path)."""

import sqlite3
from datetime import date

import pytest

import db


@pytest.fixture
def db_path(tmp_path):
    path = tmp_path / "test.db"
    db.init_db(path)
    return path


def test_assets_roundtrip(db_path):
    db.add_asset("Giro", "Bankkonto", 100, db_path)
    db.add_asset("ETF", "Depot", 500, db_path)
    assets = db.get_assets(db_path)
    assert [a["name"] for a in assets] == ["ETF", "Giro"]  # wertvollste zuerst
    db.delete_asset(assets[0]["id"], db_path)
    assert [a["name"] for a in db.get_assets(db_path)] == ["Giro"]


def test_update_asset_changes_only_that_entry(db_path):
    db.add_asset("Giro", "Bankkonto", 100, db_path)
    db.add_asset("ETF", "Depot", 500, db_path)
    etf = next(a for a in db.get_assets(db_path) if a["name"] == "ETF")
    db.update_asset(etf["id"], "MSCI World", "Depot", 650, db_path)
    assets = {a["name"]: (a["category"], a["value"]) for a in db.get_assets(db_path)}
    assert assets == {"MSCI World": ("Depot", 650.0), "Giro": ("Bankkonto", 100.0)}
    with pytest.raises(sqlite3.IntegrityError):
        db.update_asset(etf["id"], "MSCI World", "Depot", -5, db_path)


def test_update_debt_changes_only_that_entry(db_path):
    db.add_debt("Handy", "Ratenkauf", 600, db_path)
    db.add_debt("Auto", "Kredit", 4000, db_path)
    car = next(d for d in db.get_debts(db_path) if d["name"] == "Auto")
    db.update_debt(car["id"], "Autokredit", "Kredit", 3800, db_path)
    debts = {d["name"]: (d["category"], d["amount"]) for d in db.get_debts(db_path)}
    assert debts == {"Autokredit": ("Kredit", 3800.0), "Handy": ("Ratenkauf", 600.0)}


def test_debts_roundtrip(db_path):
    db.add_debt("Handy", "Ratenkauf", 600, db_path)
    db.add_debt("Dispo", "Dispo", 900, db_path)
    debts = db.get_debts(db_path)
    assert [(d["name"], d["amount"]) for d in debts] == [("Dispo", 900.0), ("Handy", 600.0)]
    db.delete_debt(debts[0]["id"], db_path)
    assert [d["name"] for d in db.get_debts(db_path)] == ["Handy"]


def test_negative_amounts_are_rejected(db_path):
    with pytest.raises(sqlite3.IntegrityError):
        db.add_debt("Falsch", "Kredit", -1, db_path)
    with pytest.raises(sqlite3.IntegrityError):
        db.add_asset("Falsch", "Depot", -1, db_path)


def test_goal_is_overwritten(db_path):
    assert db.get_goal(db_path) is None
    db.save_goal("Auto", 5000, 100, date(2028, 6, 1), db_path=db_path)
    db.save_goal("Reise", 2000, 50, db_path=db_path)  # ohne Datum: altes Datum wird entfernt
    assert db.get_goal(db_path) == {"name": "Reise", "target": 2000.0, "monthly_rate": 50.0,
                                    "deadline": None}
    db.save_goal("Reise", 2000, 50, date(2027, 8, 1), db_path=db_path)
    assert db.get_goal(db_path)["deadline"] == date(2027, 8, 1)


def test_snapshots(db_path):
    assert db.get_last_snapshot_before(date(2026, 11, 4), db_path) is None
    db.save_snapshot(date(2026, 11, 1), 3000, db_path)
    db.save_snapshot(date(2026, 11, 3), 3500, db_path)
    db.save_snapshot(date(2026, 11, 3), 4000, db_path)  # gleicher Tag: überschreibt
    db.save_snapshot(date(2026, 11, 4), 4500, db_path)  # heute: zählt nicht als "vorher"
    assert db.get_last_snapshot_before(date(2026, 11, 4), db_path) == {"day": date(2026, 11, 3), "value": 4000.0}
    assert db.get_last_snapshot_before(date(2026, 11, 2), db_path) == {"day": date(2026, 11, 1), "value": 3000.0}


def test_settings_roundtrip(db_path):
    assert db.get_setting("achievements_seen", db_path=db_path) is None
    assert db.get_setting("fehlt", default=0, db_path=db_path) == 0
    db.set_setting("achievements_seen", {"level": 2, "badges": ["first_step"]}, db_path)
    db.set_setting("achievements_seen", {"level": 3, "badges": ["first_step", "goal_set"]}, db_path)
    assert db.get_setting("achievements_seen", db_path=db_path) == {"level": 3, "badges": ["first_step", "goal_set"]}


def test_init_db_adds_debts_table_to_existing_database(tmp_path):
    """Eine Datenbank aus Etappe 1 (ohne Schulden-Tabelle) bekommt die Tabelle beim Start dazu."""
    path = tmp_path / "alt.db"
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE assets (id INTEGER PRIMARY KEY, name TEXT, category TEXT, value REAL, created_at TEXT)")
    conn.execute("INSERT INTO assets VALUES (1, 'Giro', 'Bankkonto', 100, '2026-01-01')")
    conn.commit()
    conn.close()

    db.init_db(path)
    assert db.get_debts(path) == []
    assert db.get_assets(path)[0]["name"] == "Giro"  # alte Daten bleiben erhalten


def test_saving_without_account_leaves_assets_alone(db_path):
    db.add_asset("Tagesgeld", "Bankkonto", 1000, db_path)
    db.add_saving(date(2026, 11, 3), 200, "Gehalt", db_path=db_path)
    db.add_saving(date(2026, 11, 10), -50, "Konzert", db_path=db_path)
    savings = db.get_savings(db_path)
    assert [(s["day"], s["amount"], s["asset_name"]) for s in savings] == [
        (date(2026, 11, 10), -50.0, None), (date(2026, 11, 3), 200.0, None)]  # neueste zuerst
    assert db.get_assets(db_path)[0]["value"] == 1000


def test_booked_saving_moves_account_and_delete_reverts_it(db_path):
    db.add_asset("Tagesgeld", "Bankkonto", 1000, db_path)
    account = db.get_assets(db_path)[0]["id"]
    db.add_saving(date(2026, 11, 3), 250, asset_id=account, db_path=db_path)
    assert db.get_assets(db_path)[0]["value"] == 1250
    saving = db.get_savings(db_path)[0]
    assert saving["asset_name"] == "Tagesgeld"
    db.delete_saving(saving["id"], db_path)
    assert db.get_assets(db_path)[0]["value"] == 1000
    assert db.get_savings(db_path) == []


def test_saving_of_zero_is_rejected(db_path):
    with pytest.raises(sqlite3.IntegrityError):
        db.add_saving(date(2026, 11, 3), 0, db_path=db_path)


def test_saving_survives_deleted_account(db_path):
    db.add_asset("Tagesgeld", "Bankkonto", 1000, db_path)
    account = db.get_assets(db_path)[0]["id"]
    db.add_saving(date(2026, 11, 3), 100, asset_id=account, db_path=db_path)
    db.delete_asset(account, db_path)
    saving = db.get_savings(db_path)[0]
    assert saving["asset_name"] is None
    db.delete_saving(saving["id"], db_path)  # darf nicht abstürzen
    assert db.get_savings(db_path) == []


def test_history_is_sorted_oldest_first(db_path):
    db.save_snapshot(date(2026, 11, 3), 3500, db_path)
    db.save_snapshot(date(2026, 11, 1), 3000, db_path)
    assert db.get_history(db_path) == [
        {"day": date(2026, 11, 1), "value": 3000.0}, {"day": date(2026, 11, 3), "value": 3500.0}]


def test_old_database_gets_deadline_column(tmp_path):
    # Eine Datenbank aus der Zeit vor dem Zieldatum: Tabelle goal ohne Spalte deadline
    path = tmp_path / "alt.db"
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE goal (id INTEGER PRIMARY KEY CHECK (id = 1), name TEXT NOT NULL, "
                 "target REAL NOT NULL, monthly_rate REAL NOT NULL)")
    conn.execute("INSERT INTO goal VALUES (1, 'Auto', 5000, 100)")
    conn.commit()
    conn.close()
    db.init_db(path)  # wird beim App-Start aufgerufen
    assert db.get_goal(path) == {"name": "Auto", "target": 5000.0, "monthly_rate": 100.0, "deadline": None}
    db.init_db(path)  # ein zweites Mal schadet nicht


# --- Wunschliste ---------------------------------------------------------------

def test_wishes_roundtrip(db_path):
    db.add_wish("Uhr", 99.5, date(2026, 2, 1), db_path)
    db.add_wish("Konsole", 500, date(2026, 1, 1), db_path)
    wishes = db.get_wishes(db_path)
    assert [w["name"] for w in wishes] == ["Konsole", "Uhr"]          # älteste zuerst
    assert wishes[0]["added"] == date(2026, 1, 1)
    assert (wishes[0]["status"], wishes[0]["decided"]) == ("open", None)
    db.delete_wish(wishes[0]["id"], db_path)
    assert [w["name"] for w in db.get_wishes(db_path)] == ["Uhr"]


@pytest.mark.parametrize("status, balance, amount, note", [
    ("skipped", 1100, 100, "Verzichtet: Uhr"),
    ("bought", 900, -100, "Gekauft: Uhr"),
])
def test_decide_wish_books_the_amount_once(db_path, status, balance, amount, note):
    db.add_asset("Giro", "Bankkonto", 1000, db_path)
    account = db.get_assets(db_path)[0]["id"]
    db.add_wish("Uhr", 100, date(2026, 1, 1), db_path)
    wish_id = db.get_wishes(db_path)[0]["id"]

    assert db.decide_wish(wish_id, status, date(2026, 2, 1), True, account, db_path) is True
    assert db.decide_wish(wish_id, status, date(2026, 2, 1), True, account, db_path) is False  # Doppelklick
    assert db.get_assets(db_path)[0]["value"] == balance
    assert [(s["amount"], s["note"]) for s in db.get_savings(db_path)] == [(amount, note)]
    wish = db.get_wishes(db_path)[0]
    assert (wish["status"], wish["decided"]) == (status, date(2026, 2, 1))


def test_decide_wish_without_booking(db_path):
    db.add_wish("Uhr", 100, date(2026, 1, 1), db_path)
    db.decide_wish(db.get_wishes(db_path)[0]["id"], "skipped", date(2026, 2, 1), db_path=db_path)
    assert db.get_savings(db_path) == []


def test_old_database_gets_the_wishes_table(db_path):
    """Wer die App schon benutzt, hat die Tabelle noch nicht. init_db legt sie an, der Rest bleibt."""
    db.add_asset("Giro", "Bankkonto", 100, db_path)
    conn = sqlite3.connect(db_path)
    conn.execute("DROP TABLE wishes")
    conn.commit()
    conn.close()
    db.init_db(db_path)
    assert db.get_wishes(db_path) == []
    assert [a["name"] for a in db.get_assets(db_path)] == ["Giro"]


def test_cancel_subscription_raises_the_rate_once(db_path):
    db.save_goal("Ziel", 1000, 100, db_path=db_path)
    db.add_subscription("Streaming", 13.99, "monthly", db_path)
    sub_id = db.get_subscriptions(db_path)[0]["id"]
    day = date(2026, 12, 24)
    assert db.cancel_subscription(sub_id, day, 13.99, db_path) is True
    assert db.cancel_subscription(sub_id, day, 13.99, db_path) is False      # Doppelklick
    assert db.get_goal(db_path)["monthly_rate"] == 113.99
    assert db.get_subscriptions(db_path)[0]["cancelled"] == day
    db.delete_subscription(sub_id, db_path)
    assert db.get_subscriptions(db_path) == []


def test_subscription_rejects_invalid_values(db_path):
    for amount, cycle in [(0, "monthly"), (-5, "yearly"), (5, "weekly")]:
        with pytest.raises(sqlite3.IntegrityError):
            db.add_subscription("X", amount, cycle, db_path)
