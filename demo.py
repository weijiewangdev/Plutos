"""Demo-Modus: realistische Beispieldaten in einer eigenen Datenbank-Datei.

Die Beispieldaten landen in demo.db, nie in finanzen.db. Deine echten Daten
werden dadurch weder gelesen noch verändert.
"""

from datetime import date, timedelta
from pathlib import Path

import db
import logic

DEMO_DB_PATH = Path(__file__).parent / "demo.db"

# (Name, Kategorie, Wert) – bunt gemischt, damit jede Ansicht etwas zu zeigen hat
DEMO_ASSETS = [
    ("ETF-Sparplan Welt", "Depot", 9_400),
    ("VW Polo, Bj. 2016", "Auto", 6_500),
    ("Tagesgeld", "Bankkonto", 4_800),
    ("Girokonto", "Bankkonto", 2_150),
    ("Bitcoin", "Krypto", 1_250),
    ("Pokémon-Karten-Sammlung", "Sammelkarten", 780),
    ("Jordan 1 Retro High", "Sneaker", 340),
    ("Sammlerfiguren", "Collectibles", 290),
    ("Vintage-Jeansjacke", "Kleidung", 160),
]
DEMO_DEBTS = [
    ("Autokredit", "Kredit", 4_200),
    ("Handy-Ratenkauf", "Ratenkauf", 360),
]
# Nettovermögen 21.110 € von 30.000 €: 70 %, also Meilensteine 25 und 50 % erreicht, 75 % offen
DEMO_GOAL = ("Eigene Wohnung: Kaution und Möbel", 30_000, 400)
# Sparbuch der letzten Monate: (wie viele Monate zurück, Tag, Betrag, Notiz).
# Vor 5 Monaten ging es ins Minus (neues Handy), seitdem jeden Monat im Plus: Serie von 5 Monaten.
# Die Einträge sind nicht auf Konten gebucht, damit die Vermögenswerte oben unverändert bleiben.
DEMO_SAVINGS = [
    (5, 1, 400, "Gehalt"), (5, 18, -550, "Neues Handy"),
    (4, 1, 400, "Gehalt"), (4, 22, -120, "Festival"),
    (3, 1, 400, "Gehalt"), (3, 15, 80, "Flohmarkt"),
    (2, 1, 400, "Gehalt"), (2, 27, -60, "Geschenk für Mama"),
    (1, 1, 400, "Gehalt"), (1, 12, 150, "Nebenjob"),
    (0, 1, 250, "Gehalt (erster Teil)"),
]
# So viel weniger war es gestern, damit das Dashboard eine Veränderung zeigt
DEMO_CHANGE_SINCE_YESTERDAY = 250


def _month_start(today, months_back):
    """Der 1. des Monats, der `months_back` Monate vor `today` liegt."""
    year, month = today.year, today.month - months_back
    while month < 1:
        month += 12
        year -= 1
    return date(year, month, 1)


def build_demo_database(path=DEMO_DB_PATH, today=None):
    """Legt die Demo-Datenbank neu an. Eine alte Demo (mit Änderungen beim Vorführen) wird ersetzt."""
    today = today or date.today()
    path = Path(path)
    path.unlink(missing_ok=True)  # immer frisch starten
    db.init_db(path)

    for name, category, value in DEMO_ASSETS:
        db.add_asset(name, category, value, path)
    for name, category, amount in DEMO_DEBTS:
        db.add_debt(name, category, amount, path)
    db.save_goal(*DEMO_GOAL, path)
    for months_back, day, amount, note in DEMO_SAVINGS:
        db.add_saving(_month_start(today, months_back).replace(day=day), amount, note, db_path=path)

    assets, debts, goal = db.get_assets(path), db.get_debts(path), db.get_goal(path)
    streak = logic.saving_streak(db.get_savings(path), today)
    net_worth = logic.net_worth(assets, debts)
    db.save_snapshot(today - timedelta(days=1), net_worth - DEMO_CHANGE_SINCE_YESTERDAY, path)

    # Kein Onboarding, und die schon erreichten Erfolge gelten als gefeiert, damit beim
    # Einschalten nicht alles auf einmal feiert. Was man beim Vorführen neu erreicht, wird gefeiert.
    db.set_setting("onboarding_done", True, path)
    unlocked = [b["key"] for b in logic.get_badges(assets, debts, goal, streak["months"]) if b["unlocked"]]
    db.set_setting("achievements_seen",
                   {"level": logic.get_level(net_worth)["number"], "badges": unlocked}, path)
