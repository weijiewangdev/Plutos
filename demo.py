"""Demo-Modus: realistische Beispieldaten in einer eigenen Datenbank-Datei.

Die Beispieldaten landen in demo.db, nie in finanzen.db. Deine echten Daten
werden dadurch weder gelesen noch verändert.
"""

import math
from datetime import date, timedelta
from pathlib import Path

import db
import logic

DEMO_DB_PATH = db.DATA_DIR / "demo.db"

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
# Spargeld 13.040 € von 20.000 €: 65 %, also Meilensteine 25 und 50 % erreicht, 75 % offen
DEMO_GOAL = ("Eigene Wohnung: Kaution und Möbel", 20_000, 400)
# Zieldatum: in 15 Monaten. Mit 400 € im Monat dauert es 18 Monate, die Demo zeigt also,
# wie die App eine höhere Sparrate (464,00 €) vorschlägt.
DEMO_GOAL_MONTHS = 15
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
# Wunschliste: (Name, Preis, vor wie vielen Tagen eingetragen, Ausgang, vor wie vielen Tagen entschieden)
DEMO_WISHES = [
    ("Smartwatch", 249, 75, "skipped", 41),
    ("Festival-Ticket", 119, 60, "bought", 28),
    ("Neue Sneaker", 210, 33, None, None),        # Bedenkzeit vorbei: jetzt entscheiden
    ("Spielekonsole", 549, 12, None, None),       # noch 18 Tage
]
# Abos: (Name, Betrag, Rhythmus, vor wie vielen Tagen gekündigt oder None)
DEMO_SUBSCRIPTIONS = [
    ("Serien-Streaming", 13.99, "monthly", None),
    ("Musik-Streaming", 10.99, "monthly", None),
    ("Fitnessstudio", 29.90, "monthly", None),
    ("Versand-Mitgliedschaft", 89.90, "yearly", None),
    ("Zeitschrift", 12.50, "monthly", 50),
]
DEMO_AGE = 24           # damit die Zeitreise auch ein Alter zeigt
DEMO_FIGURE = {"name": "Alex", "skin": "warm", "hair": "locken", "hair_color": "braun", "shirt": "gruen",
               "extra": "keins", "pet": "auto"}  # auto: das neueste Haustier, hier die Katze
DEMO_HOURLY_WAGE = 15   # Nettolohn pro Stunde für den Kauf-Check
# So viel weniger war es gestern, damit das Dashboard eine Veränderung zeigt
DEMO_CHANGE_SINCE_YESTERDAY = 250


def demo_history(today, net_worth, days=180):
    """Erfundener Verlauf des Nettovermögens über `days` Tage, als Liste von (Tag, Wert).

    Aufwärtstrend um gut 5.000 €, kleine Schwankungen (Sinus) und ein Kursrutsch vor etwa
    drei Monaten, damit die Kurve echt aussieht. Kein Zufall: Jedes Mal kommt dasselbe heraus,
    das macht die Tests verlässlich. An jedem 6. Tag fehlt der Wert (App nicht geöffnet).
    Gestern ist genau DEMO_CHANGE_SINCE_YESTERDAY weniger als heute.
    """
    yesterday_value = net_worth - DEMO_CHANGE_SINCE_YESTERDAY
    start_value = yesterday_value - 5_200
    points = []
    for days_back in range(days, 1, -1):
        if days_back % 6 == 0:
            continue
        trend = start_value + (yesterday_value - start_value) * (1 - days_back / days)
        wave = 350 * math.sin(days_back / 11)
        dip = -900 * math.exp(-((days_back - 90) / 8) ** 2)  # Glockenkurve um Tag 90
        points.append((today - timedelta(days=days_back), round(trend + wave + dip, 2)))
    points.append((today - timedelta(days=1), yesterday_value))
    return points


def build_demo_database(path=None, today=None):
    """Legt die Demo-Datenbank neu an. Eine alte Demo (mit Änderungen beim Vorführen) wird ersetzt."""
    today = today or date.today()
    path = Path(path or DEMO_DB_PATH)  # erst hier nachschlagen, damit Tests den Pfad umlenken können
    path.unlink(missing_ok=True)  # immer frisch starten
    db.init_db(path)

    for name, category, value in DEMO_ASSETS:
        db.add_asset(name, category, value, path)
    for name, category, amount in DEMO_DEBTS:
        db.add_debt(name, category, amount, path)
    deadline = logic.month_start(today, DEMO_GOAL_MONTHS)
    db.save_goal(*DEMO_GOAL, deadline, db_path=path)
    for months_back, day, amount, note in DEMO_SAVINGS:
        db.add_saving(logic.month_start(today, -months_back).replace(day=day), amount, note, db_path=path)

    for name, price, added_ago, status, decided_ago in DEMO_WISHES:
        db.add_wish(name, price, today - timedelta(days=added_ago), path)
        if status:
            wish_id = max(w["id"] for w in db.get_wishes(path))  # der eben angelegte Wunsch
            db.decide_wish(wish_id, status, today - timedelta(days=decided_ago), db_path=path)
    for name, amount, cycle, cancelled_ago in DEMO_SUBSCRIPTIONS:
        db.add_subscription(name, amount, cycle, path)
        if cancelled_ago:
            newest = db.get_subscriptions(path)[-1]["id"]
            db.cancel_subscription(newest, today - timedelta(days=cancelled_ago), db_path=path)
    db.set_setting("assumptions", {**logic.DEFAULT_ASSUMPTIONS, "birth_year": today.year - DEMO_AGE}, path)
    db.set_setting("hourly_wage", DEMO_HOURLY_WAGE, path)
    db.set_setting("figure", DEMO_FIGURE, path)

    assets, debts, goal = db.get_assets(path), db.get_debts(path), db.get_goal(path)
    savings = db.get_savings(path)
    streak = logic.saving_streak(savings, today)
    net_worth = logic.net_worth(assets, debts)
    for day, value in demo_history(today, net_worth):
        db.save_snapshot(day, value, path)

    # Kein Onboarding, und die schon erreichten Erfolge gelten als gefeiert, damit beim
    # Einschalten nicht alles auf einmal feiert. Was man beim Vorführen neu erreicht, wird gefeiert.
    db.set_setting("onboarding_done", True, path)
    unlocked = [b["key"] for b in logic.get_badges(assets, debts, goal, streak["months"], savings, db.get_wishes(path))
                if b["unlocked"]]
    db.set_setting("achievements_seen",
                   {"level": logic.get_level(logic.savings_total(assets, debts))["number"], "badges": unlocked,
                    "pets": [pet["key"] for pet in logic.pets(savings) if pet["unlocked"]]}, path)
