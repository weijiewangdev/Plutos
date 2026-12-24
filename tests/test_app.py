"""Tests für die Oberfläche: Streamlit führt app.py ohne Browser aus, und wir klicken per Python.

Jeder Test arbeitet mit einem eigenen, leeren Datenordner und nie mit den echten Daten.
"""

from datetime import date, timedelta
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import backup
import db
import demo

APP = str(Path(__file__).parent.parent / "app.py")


@pytest.fixture
def paths(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "finanzen.db")
    monkeypatch.setattr(demo, "DEMO_DB_PATH", tmp_path / "demo.db")
    return tmp_path


@pytest.fixture
def app(paths):
    """Die App im Demo-Modus. Die Demo-Datenbank liegt im Testordner."""
    demo.build_demo_database(demo.DEMO_DB_PATH)
    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["demo_mode"] = True
    return ok(at.run())


def ok(at):
    assert [e.value for e in at.exception] == []
    return at


def markdown(at):
    return "\n".join(m.value for m in at.markdown)


def test_all_tabs_render(app):
    assert [t.label for t in app.tabs][5:7] == ["🛒 Wünsche", "🔮 Zukunft"]
    text = markdown(app)
    assert "Deine Stationen" in text and "Bedenkzeit vorbei" in text


def test_empty_app_renders(paths):
    """Ohne Einträge, ohne Ziel: nichts darf abstürzen oder durch 0 teilen."""
    db.init_db(db.DB_PATH)
    db.set_setting("onboarding_done", True, db.DB_PATH)
    at = ok(AppTest.from_file(APP, default_timeout=60).run())
    assert "Noch keine Wünsche" in markdown(at)
    ok(at.slider(key="future_years").set_value(40).run())
    ok(at.number_input(key="wish_price").set_value(100.0).run())


@pytest.mark.parametrize("years", [0, 1, 40])
def test_time_travel_to_the_edges(app, years):
    ok(app.slider(key="future_years").set_value(years).run())
    assert ("Heute" if years == 0 else str(date.today().year + years)) in markdown(app)


def test_assumptions_are_saved(app):
    ok(app.slider(key="future_return").set_value(7.0).run())
    assert db.get_setting("assumptions", db_path=demo.DEMO_DB_PATH)["annual_return"] == 7.0


def test_check_and_remember_a_wish(app):
    app.text_input(key="wish_name").set_value("<b>Drohne</b>")
    ok(app.number_input(key="wish_price").set_value(400.0).run())
    assert "nach hinten" in markdown(app)
    ok(app.button(key="remember_wish").click().run())
    assert any(w["name"] == "<b>Drohne</b>" for w in db.get_wishes(demo.DEMO_DB_PATH))
    assert "&lt;b&gt;Drohne&lt;/b&gt;" in markdown(app)          # als Text, nicht als HTML
    assert app.number_input(key="wish_price").value is None      # Felder sind wieder leer


def test_skip_a_wish_and_book_it(app):
    wish = next(w for w in db.get_wishes(demo.DEMO_DB_PATH) if w["name"] == "Neue Sneaker")
    before = len(db.get_savings(demo.DEMO_DB_PATH))
    opener = f"decide_{wish['id']}"
    ok(app.button(key=opener).click().run())
    # Im Browser startet im Dialog nur der Dialog neu, hier immer die ganze Seite. Deshalb den
    # Öffnen-Button noch einmal mitklicken, sonst wäre das Fenster beim Speichern schon zu.
    app.button(key=opener).click()
    next(s for s in app.selectbox if s.label == "Betrag zur Seite gelegt?").select("buch")
    ok(next(b for b in app.button if b.label.startswith("✅ So machen")).click().run())
    after = next(w for w in db.get_wishes(demo.DEMO_DB_PATH) if w["id"] == wish["id"])
    assert after["status"] == "skipped"
    assert len(db.get_savings(demo.DEMO_DB_PATH)) == before + 1


def test_switching_demo_off_does_not_carry_values_over(app):
    """Annahmen aus der Demo dürfen nicht in den echten Daten landen."""
    ok(app.slider(key="future_return").set_value(9.0).run())
    db.init_db(db.DB_PATH)
    db.set_setting("onboarding_done", True, db.DB_PATH)
    ok(app.toggle(key="demo_mode").set_value(False).run())
    stored = db.get_setting("assumptions", db_path=db.DB_PATH)
    assert stored is None or stored["annual_return"] == 5.0
    assert db.get_wishes(db.DB_PATH) == []


def test_design_the_figure(app):
    app.button(key="edit_figure").click().run()
    ok(app)
    app.button(key="edit_figure").click()                       # Dialog offen halten, siehe oben
    app.text_input(key="figure_name").set_value("Kim")
    app.pills(key="figure_hair").set_value("lang")
    ok(app.button(key="save_figure").click().run())
    figure = db.get_setting("figure", db_path=demo.DEMO_DB_PATH)
    assert (figure["name"], figure["hair"], figure["pet"]) == ("Kim", "lang", "auto")


def test_click_through_the_recap(app):
    ok(app.button(key="open_recap").click().run())
    assert "Hi Alex!" in markdown(app)
    expected = ["Du hast gespart", "Dein bester Monat", "Erst nachgedacht", "Comeback"]
    for slide, text in enumerate(expected, start=1):
        app.session_state["recap_slide"] = slide
        app.button(key="open_recap").click()                    # Dialog offen halten, siehe oben
        assert text in markdown(ok(app.run()))
    app.session_state["recap_slide"] = 5                        # letzte Seite: die Karte
    app.button(key="open_recap").click()
    assert ok(app.run()).toggle(key="recap_amounts").value is False
    app.button(key="open_recap").click()
    ok(app.button(key="recap_done").click().run())
    assert 'class="recap-slide"' not in markdown(app)              # zu, nicht zurück auf Seite 1
    assert app.session_state["recap_slide"] == 0


def test_new_pet_is_celebrated_once(app):
    """Der sechste Monat in Folge bringt den Hund. Beim zweiten Laden feiert nichts mehr."""
    for entry in db.get_savings(demo.DEMO_DB_PATH):
        if entry["amount"] == -550:
            db.delete_saving(entry["id"], db_path=demo.DEMO_DB_PATH)
    assert "Neues Haustier: 🐶 Hund" in markdown(ok(app.run()))
    assert "Neues Haustier" not in markdown(ok(app.run()))


def test_luck_and_bad_luck(app):
    ok(app.toggle(key="future_luck").set_value(True).run())
    assert "von 100** Verläufen" in markdown(app)
    ok(app.slider(key="future_years").set_value(0).run())


def test_cancel_a_subscription(app):
    sub = next(s for s in db.get_subscriptions(demo.DEMO_DB_PATH) if s["name"] == "Fitnessstudio")
    ok(app.button(key=f"cancel_abo_{sub['id']}").click().run())
    app.button(key=f"cancel_abo_{sub['id']}").click()            # Dialog offen halten, siehe oben
    ok(app.button(key="abo_confirm").click().run())
    assert db.get_goal(demo.DEMO_DB_PATH)["monthly_rate"] == 429.90


def test_backup_only_for_real_data(app, paths):
    assert not [b for b in app.button if b.key == "open_restore"]
    ok(app.toggle(key="demo_mode").set_value(False).run())
    ok(app.button(key="open_restore").click().run())


def test_restore_in_the_app(paths):
    """Neuer Rechner: Sicherung einspielen, das Onboarding ist weg und die Daten sind da."""
    demo.build_demo_database(paths / "quelle.db")
    raw = backup.export_json(paths / "quelle.db").encode()
    at = ok(AppTest.from_file(APP, default_timeout=60).run())
    assert "Willkommen bei LevelUp" in markdown(at)
    ok(at.button(key="open_restore").click().run())

    at.button(key="open_restore").click()                        # Dialog offen halten, siehe oben
    ok(at.file_uploader(key="restore_file").upload("kaputt.json", b"{}", "application/json").run())
    assert "nichts verändert" in at.error[0].value

    at.button(key="open_restore").click()
    ok(at.file_uploader(key="restore_file").upload("sicherung.json", raw, "application/json").run())
    at.button(key="open_restore").click()
    ok(at.button(key="restore_confirm").click().run())
    assert "Willkommen bei LevelUp" not in markdown(at)
    assert "🔁 Abo-Check" in [s.value for s in at.subheader]
    assert len(db.get_subscriptions(db.DB_PATH)) == len(demo.DEMO_SUBSCRIPTIONS)
    assert len(list(paths.glob("finanzen-vor-import-*.db"))) == 1
