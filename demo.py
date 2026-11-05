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
# So viel weniger war es gestern, damit das Dashboard eine Veränderung zeigt
DEMO_CHANGE_SINCE_YESTERDAY = 250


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

    assets, debts, goal = db.get_assets(path), db.get_debts(path), db.get_goal(path)
    net_worth = logic.net_worth(assets, debts)
    db.save_snapshot(today - timedelta(days=1), net_worth - DEMO_CHANGE_SINCE_YESTERDAY, path)

    # Kein Onboarding, und die schon erreichten Erfolge gelten als gefeiert, damit beim
    # Einschalten nicht alles auf einmal feiert. Was man beim Vorführen neu erreicht, wird gefeiert.
    db.set_setting("onboarding_done", True, path)
    unlocked = [b["key"] for b in logic.get_badges(assets, debts, goal) if b["unlocked"]]
    db.set_setting("achievements_seen",
                   {"level": logic.get_level(net_worth)["number"], "badges": unlocked}, path)
