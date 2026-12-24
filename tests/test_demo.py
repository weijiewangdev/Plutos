"""Tests für den Demo-Modus: realistische Beispieldaten, getrennt von den echten Daten."""

from datetime import date

import db
import demo
import logic


def test_demo_data_is_realistic(tmp_path):
    path = tmp_path / "demo.db"
    demo.build_demo_database(path, today=date(2026, 11, 5))
    assets, debts, goal = db.get_assets(path), db.get_debts(path), db.get_goal(path)

    assert len(logic.totals_by_category(assets)) >= 5          # verschiedene Kategorien
    assert any(d["category"] == "Kredit" for d in debts)       # ein Kredit
    assert goal is not None                                     # ein Sparziel
    unlocked = [b for b in logic.get_badges(assets, debts, goal) if b["unlocked"]]
    assert len(unlocked) >= 4                                   # mehrere Abzeichen
    assert db.get_setting("onboarding_done", db_path=path) is True
    # Gestern war es etwas weniger, damit das Dashboard eine Veränderung zeigt
    assert db.get_last_snapshot_before(date(2026, 11, 5), path) is not None
    # Sparbuch mit Serie, auch über einen Jahreswechsel hinweg (Januar: 5 Monate zurück = August)
    assert logic.saving_streak(db.get_savings(path), date(2026, 11, 5)) == {"months": 5, "this_month": True}
    january = tmp_path / "january.db"
    demo.build_demo_database(january, today=date(2027, 1, 20))
    assert logic.saving_streak(db.get_savings(january), date(2027, 1, 20))["months"] == 5


def test_demo_starts_fresh_every_time(tmp_path):
    path = tmp_path / "demo.db"
    demo.build_demo_database(path)
    db.add_asset("Beim Vorführen angelegt", "Depot", 1, path)
    demo.build_demo_database(path)
    assert len(db.get_assets(path)) == len(demo.DEMO_ASSETS)


def test_demo_never_touches_real_data(tmp_path):
    real = tmp_path / "finanzen.db"
    db.init_db(real)
    db.add_asset("Mein echtes Konto", "Bankkonto", 123, real)

    demo.build_demo_database(tmp_path / "demo.db")
    assert [a["name"] for a in db.get_assets(real)] == ["Mein echtes Konto"]


def test_database_object_is_bound_to_one_file(tmp_path):
    first, second = db.Database(tmp_path / "a.db"), db.Database(tmp_path / "b.db")
    first.init_db()
    second.init_db()
    first.add_asset("Nur in A", "Depot", 1)
    asset_id = first.get_assets()[0]["id"]

    second.delete_asset(asset_id)                  # gleiche id, aber andere Datei: A bleibt
    assert second.get_assets() == []
    assert [a["name"] for a in first.get_assets()] == ["Nur in A"]
    # Eine weitergereichte Funktion (wie im Lösch-Dialog) bleibt an ihre Datei gebunden
    delete = first.delete_asset
    delete(asset_id)
    assert first.get_assets() == []


def test_demo_history_ends_yesterday_and_rises(tmp_path):
    today = date(2026, 11, 17)
    path = tmp_path / "demo.db"
    demo.build_demo_database(path, today=today)
    history = db.get_history(path)
    assert len(history) > 100                                  # ein halbes Jahr, mit Lücken
    assert history[-1]["day"] == date(2026, 11, 16)            # heute speichert erst die App
    net_worth = logic.net_worth(db.get_assets(path), db.get_debts(path))
    assert history[-1]["value"] == net_worth - demo.DEMO_CHANGE_SINCE_YESTERDAY
    assert history[0]["value"] < history[-1]["value"] - 4000   # klarer Aufwärtstrend


def test_demo_shows_wishes_in_every_state(tmp_path):
    path = tmp_path / "demo.db"
    today = date(2026, 11, 5)
    demo.build_demo_database(path, today=today)
    wishes = db.get_wishes(path)
    assert {w["status"] for w in wishes} == {"open", "bought", "skipped"}
    days_left = [logic.wish_wait(w, today)["days_left"] for w in wishes if w["status"] == "open"]
    assert 0 in days_left and max(days_left) > 0               # einer ist reif, einer wartet noch
    assert any(logic.thought_through(w) for w in wishes)       # Abzeichen „Gut überlegt“
