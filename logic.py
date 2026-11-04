"""Reine Rechenlogik: kein Streamlit, keine Datenbank.

Jede Funktion bekommt Werte rein und gibt ein Ergebnis zurück. Dadurch kann man
sie einzeln ausprobieren und testen, ohne die App zu starten.
"""

import math
from datetime import date

# Kategorie -> Emoji. Die Reihenfolge hier ist auch die Reihenfolge im Auswahlfeld.
CATEGORIES = {
    "Bankkonto": "🏦",
    "Depot": "📈",
    "Krypto": "🪙",
    "Sammelkarten": "🃏",
    "Sneaker": "👟",
    "Kleidung": "👕",
    "Collectibles": "🧸",
    "Auto": "🚗",
}

# Arten von Schulden -> Emoji
DEBT_CATEGORIES = {
    "Kredit": "🏦",
    "Ratenkauf": "🛒",
    "Dispo": "💳",
    "Studienkredit": "🎓",
    "Privat geliehen": "🤝",
    "Sonstiges": "📄",
}

# Level-System: ab welchem Nettovermögen man welches Level erreicht.
LEVELS = [
    (0, "Sparschwein-Rookie", "🐣"),
    (1_000, "Münzsammler", "🪙"),
    (5_000, "Budget-Boss", "💼"),
    (10_000, "Vermögens-Ninja", "🥷"),
    (25_000, "Investment-Held", "🦸"),
    (50_000, "Finanz-Legende", "👑"),
    (100_000, "Six-Figure-Champion", "🚀"),
]

MONTH_NAMES = [
    "Januar", "Februar", "März", "April", "Mai", "Juni",
    "Juli", "August", "September", "Oktober", "November", "Dezember",
]


def format_eur(value):
    """Formatiert eine Zahl deutsch: 1234.5 -> '1.234,50 €'."""
    text = f"{value:,.2f}"  # englisches Format: 1,234.50
    # Komma und Punkt tauschen, über einen Platzhalter X
    text = text.replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{text} €"


def total_assets(assets):
    """Summe aller Vermögenswerte (Brutto, ohne Schulden)."""
    return sum(asset["value"] for asset in assets)


def total_debts(debts):
    """Summe aller Schulden."""
    return sum(debt["amount"] for debt in debts)


def net_worth(assets, debts):
    """Nettovermögen = Vermögen minus Schulden. Kann auch negativ sein."""
    return total_assets(assets) - total_debts(debts)


def totals_by_category(assets):
    """Summiert die Werte pro Kategorie, z. B. {'Depot': 1200.0, 'Sneaker': 350.0}.

    Kategorien ohne Einträge tauchen nicht auf.
    """
    totals = {}
    for asset in assets:
        totals[asset["category"]] = totals.get(asset["category"], 0) + asset["value"]
    return totals


def months_to_goal(current, target, monthly_rate):
    """Wie viele Monate fehlen noch bis zum Ziel?

    - 0, wenn das Ziel schon erreicht ist
    - None, wenn es mit der Sparrate nie erreicht wird (Sparrate 0)
    - sonst aufgerundet, denn nach 3,2 Monaten ist man erst im 4. Monat am Ziel
    """
    missing = target - current
    if missing <= 0:
        return 0
    if monthly_rate <= 0:
        return None
    return math.ceil(missing / monthly_rate)


def net_worth_change(current, previous):
    """Veränderung gegenüber einem früheren Wert.

    Gibt {'diff': Betrag, 'percent': Anteil oder None} zurück. Prozent gibt es nur,
    wenn der frühere Wert positiv war; bei 0 oder negativem Startwert wäre die Angabe irreführend.
    """
    diff = current - previous
    percent = diff / previous if previous > 0 else None
    return {"diff": diff, "percent": percent}


def format_day(day):
    """Datum deutsch: date(2026, 11, 3) -> '3. November 2026'."""
    return f"{day.day}. {MONTH_NAMES[day.month - 1]} {day.year}"


def required_monthly_rate(current, target, months):
    """Wie viel muss man pro Monat sparen, um das Ziel in `months` Monaten zu erreichen?

    - 0.0, wenn das Ziel schon erreicht ist
    - None, wenn months nicht positiv ist
    - sonst auf den Cent aufgerundet, damit es sicher reicht
    """
    missing = target - current
    if missing <= 0:
        return 0.0
    if months <= 0:
        return None
    return math.ceil(missing / months * 100) / 100


def goal_progress(current, target):
    """Fortschritt als Zahl zwischen 0.0 und 1.0 (für den Balken)."""
    if target <= 0:
        return 0.0
    return max(0.0, min(current / target, 1.0))


def target_month(months, today=None):
    """Monat und Jahr, in dem das Ziel erreicht wird, z. B. 'März 2028'."""
    today = today or date.today()
    # Monate ab Jahr 0 zählen, dazuaddieren und wieder in Jahr + Monat zerlegen
    total = today.year * 12 + (today.month - 1) + months
    year, month_index = divmod(total, 12)
    return f"{MONTH_NAMES[month_index]} {year}"


def get_level(value):
    """Findet das aktuelle Level und wie weit es bis zum nächsten ist."""
    index = 0
    for i, (threshold, _, _) in enumerate(LEVELS):
        if value >= threshold:
            index = i

    threshold, name, emoji = LEVELS[index]
    is_max = index == len(LEVELS) - 1
    next_threshold = None if is_max else LEVELS[index + 1][0]

    if is_max:
        progress = 1.0
    else:
        # max(0, ...): bei negativem Nettovermögen bleibt der Balken leer statt negativ
        progress = max(0.0, (value - threshold) / (next_threshold - threshold))

    return {
        "number": index + 1,
        "name": name,
        "emoji": emoji,
        "next_threshold": next_threshold,
        "progress": progress,
    }


def get_badges(assets, debts, goal):
    """Abzeichen, die man freischalten kann. Gibt (emoji, titel, beschreibung, freigeschaltet) zurück."""
    categories = set(totals_by_category(assets))
    progress = goal_progress(net_worth(assets, debts), goal["target"]) if goal else 0.0

    return [
        ("🌱", "Erster Schritt", "Ersten Vermögenswert erfasst", len(assets) >= 1),
        ("🧩", "Diversifiziert", "Vermögen in 3+ Kategorien", len(categories) >= 3),
        ("💎", "Sammler", "Sammelkarten, Sneaker oder Collectibles",
         bool(categories & {"Sammelkarten", "Sneaker", "Collectibles"})),
        ("🎯", "Ziel gesetzt", "Ein Sparziel festgelegt", goal is not None),
        ("⚡", "Halbzeit", "50 % des Sparziels erreicht", progress >= 0.5),
        ("🏆", "Ziel erreicht", "Sparziel geschafft", goal is not None and progress >= 1.0),
    ]
