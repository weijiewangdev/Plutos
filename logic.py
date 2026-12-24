"""Reine Rechenlogik: kein Streamlit, keine Datenbank.

Jede Funktion bekommt Werte rein und gibt ein Ergebnis zurück. Dadurch kann man
sie einzeln ausprobieren und testen, ohne die App zu starten.
"""

import math
from datetime import date, timedelta

import numpy as np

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

# Auf diese Arten von Vermögen kann man im Sparbuch Geld buchen (Konten, keine Sneaker oder Autos).
SAVING_CATEGORIES = ["Bankkonto", "Depot", "Krypto"]

# Das Pixel-Zimmer auf der Startseite: Jedes Möbelstück steht für einige Kategorien.
# Klickt man es an, sieht man genau diese Vermögenswerte. Jede Kategorie gehört zu genau einem Möbelstück.
# "example" ist der Beispielname im Eingabefeld, passend zum Möbelstück.
ROOMS = {
    "schrank": {"name": "Kleiderschrank", "emoji": "👕", "categories": ["Kleidung", "Sneaker"],
                "example": "z. B. Jordan 1 Chicago"},
    "regal": {"name": "Sammlerregal", "emoji": "🃏", "categories": ["Sammelkarten", "Collectibles"],
              "example": "z. B. Glurak Holo 1. Edition"},
    "pc": {"name": "Trading-PC", "emoji": "📈", "categories": ["Depot", "Krypto"],
           "example": "z. B. ETF-Sparplan"},
    "truhe": {"name": "Schatztruhe", "emoji": "🏦", "categories": ["Bankkonto"],
              "example": "z. B. Tagesgeldkonto"},
    "garage": {"name": "Garage", "emoji": "🚗", "categories": ["Auto"],
               "example": "z. B. VW Golf, Bj. 2018"},
}

# Das Zimmer wächst mit: Ab welchem Level welche Einrichtung dazukommt (Level, Emoji, Name).
# Level 1 ist das leere Zimmer mit den Möbeln. home_scene.py zeichnet jedes Teil mit
# data-min-level, das JavaScript blendet es ab diesem Level ein.
ROOM_UPGRADES = [
    (2, "🖼️", "Kurs-Poster"),
    (3, "🪴", "Zimmerpflanze"),
    (4, "🧶", "Teppich"),
    (5, "✨", "Lichterkette"),
    (6, "🏙️", "Skyline-Blick"),
    (7, "👑", "Kronleuchter und Krone"),
]


def room_upgrades(level_number):
    """Was im Zimmer schon freigeschaltet ist und was als Nächstes kommt.

    Ergebnis: {"unlocked": [...], "next": (Level, Emoji, Name) oder None, wenn alles da ist}
    """
    unlocked = [u for u in ROOM_UPGRADES if u[0] <= level_number]
    upcoming = [u for u in ROOM_UPGRADES if u[0] > level_number]
    return {"unlocked": unlocked, "next": upcoming[0] if upcoming else None}


def new_room_upgrades(old_level, new_level):
    """Einrichtung, die beim Aufstieg von old_level auf new_level neu dazukommt (zum Feiern)."""
    return [u for u in ROOM_UPGRADES if old_level < u[0] <= new_level]


# Arten von Schulden -> Emoji
DEBT_CATEGORIES = {
    "Kredit": "🏦",
    "Ratenkauf": "🛒",
    "Dispo": "💳",
    "Studienkredit": "🎓",
    "Privat geliehen": "🤝",
    "Sonstiges": "📄",
}

# Level-System: ab wie viel Spargeld (siehe savings_total) man welches Level erreicht.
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


def format_eur(value, decimals=2):
    """Formatiert eine Zahl deutsch: 1234.5 -> '1.234,50 €', mit decimals=0 -> '1.234 €'."""
    text = f"{value:,.{decimals}f}"  # englisches Format: 1,234.50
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


def savings_total(assets, debts):
    """Spargeld = Geld auf Konten, im Depot und in Krypto, minus Schulden.

    Danach richten sich Level, Abzeichen und Sparziel. Sneaker, Sammelkarten oder das Auto
    zählen beim Nettovermögen mit, hier aber nicht: Sonst würde die App Einkaufen genauso
    belohnen wie Sparen. Kauft man für 300 € Sneaker, sinkt das Spargeld um 300 €.
    """
    return sum(a["value"] for a in assets if a["category"] in SAVING_CATEGORIES) - total_debts(debts)


def totals_by_category(assets):
    """Summiert die Werte pro Kategorie, z. B. {'Depot': 1200.0, 'Sneaker': 350.0}.

    Kategorien ohne Einträge tauchen nicht auf.
    """
    totals = {}
    for asset in assets:
        totals[asset["category"]] = totals.get(asset["category"], 0) + asset["value"]
    return totals


def room_totals(assets):
    """Summe und Anzahl der Einträge pro Möbelstück im Pixel-Zimmer.

    Ergebnis z. B. {"pc": {"total": 3200.0, "count": 2}, "garage": {"total": 0, "count": 0}, ...}
    Möbelstücke ohne Einträge sind auch dabei (mit 0), damit das Zimmer immer vollständig ist.
    """
    result = {key: {"total": 0, "count": 0} for key in ROOMS}
    for asset in assets:
        for key, room in ROOMS.items():
            if asset["category"] in room["categories"]:
                result[key]["total"] += asset["value"]
                result[key]["count"] += 1
    return result


def month_key(day):
    """Der Monat eines Datums als Text, z. B. date(2026, 11, 17) -> "2026-11"."""
    return f"{day.year:04d}-{day.month:02d}"


def previous_month(key):
    """Der Monat davor: "2026-01" -> "2025-12"."""
    year, month = map(int, key.split("-"))
    return f"{year - 1}-12" if month == 1 else f"{year:04d}-{month - 1:02d}"


def last_months(today, count):
    """Die letzten `count` Monate bis einschließlich heute, der älteste zuerst."""
    keys = [month_key(today)]
    while len(keys) < count:
        keys.append(previous_month(keys[-1]))
    return keys[::-1]


def month_label(key, short=False):
    """ "2026-11" -> "November 2026", mit short=True -> "Nov" (für Diagramm-Achsen)."""
    year, month = map(int, key.split("-"))
    name = MONTH_NAMES[month - 1]
    return name[:3] if short else f"{name} {year}"


def savings_by_month(savings):
    """Fasst das Sparbuch pro Monat zusammen.

    Ergebnis z. B. {"2026-11": {"in": 450.0, "out": 200.0, "net": 250.0}}
    "in" sind Einzahlungen, "out" Entnahmen (positiv angegeben), "net" ist in − out.
    """
    months = {}
    for entry in savings:
        month = months.setdefault(month_key(entry["day"]), {"in": 0.0, "out": 0.0, "net": 0.0})
        if entry["amount"] > 0:
            month["in"] += entry["amount"]
        else:
            month["out"] -= entry["amount"]
        month["net"] += entry["amount"]
    return months


def saving_streak(savings, today):
    """Wie viele Monate in Folge du etwas gespart hast (Saldo des Monats über 0).

    Der laufende Monat zählt mit, sobald er im Plus ist. Ist er es (noch) nicht, ist die
    Serie nicht gerissen: Der Monat läuft ja noch. Dann zählen wir ab dem Vormonat.
    Ergebnis: {"months": Länge der Serie, "this_month": ob der laufende Monat schon zählt}
    """
    by_month = savings_by_month(savings)

    def saved(key):
        return by_month.get(key, {"net": 0})["net"] > 0

    key = month_key(today)
    this_month = saved(key)
    if not this_month:
        key = previous_month(key)
    months = 0
    while saved(key):
        months += 1
        key = previous_month(key)
    return {"months": months, "this_month": this_month}


def longest_streak(savings):
    """Die längste Serie aller Zeiten: so viele Monate in Folge wurde einmal etwas gespart.

    Anders als saving_streak zählt hier auch eine Serie, die längst gerissen ist.
    """
    saved_months = {key for key, month in savings_by_month(savings).items() if month["net"] > 0}
    longest = 0
    for key in saved_months:
        length = 0
        while key in saved_months:
            length += 1
            key = previous_month(key)
        longest = max(longest, length)
    return longest


# Haustiere fürs Zimmer: (Schlüssel, Emoji, Name, nötige Monate in Folge gespart).
# Kaufen kann man sie nicht, nur ersparen. Es zählt die längste Serie: Wer einmal aussetzt,
# verliert sein Tier nicht.
PETS = [
    ("hamster", "🐹", "Hamster", 1),
    ("katze", "🐱", "Katze", 3),
    ("hund", "🐶", "Hund", 6),
    ("drache", "🐲", "Drache", 12),
]


def pets(savings):
    """Alle Haustiere und ob sie freigeschaltet sind, das leichteste zuerst."""
    longest = longest_streak(savings)
    return [{"key": key, "emoji": emoji, "name": name, "months": months, "unlocked": longest >= months}
            for key, emoji, name, months in PETS]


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


# Zeiträume für das Verlaufsdiagramm: Beschriftung -> Anzahl Tage (None = alles)
HISTORY_RANGES = {"30 Tage": 30, "6 Monate": 182, "1 Jahr": 365, "Alles": None}


def history_in_range(history, today, days):
    """Nur die Tageswerte der letzten `days` Tage (mit heute). days=None gibt alles zurück."""
    if days is None:
        return list(history)
    first_day = today - timedelta(days=days - 1)
    return [point for point in history if point["day"] >= first_day]


def history_summary(points):
    """Kennzahlen zu einem Ausschnitt des Verlaufs, oder None bei weniger als zwei Punkten.

    change: Veränderung vom ersten zum letzten Punkt (wie net_worth_change)
    high:   der höchste Punkt (Rekord) als {"day", "value"}
    days:   wie viele Tage zwischen erstem und letztem Punkt liegen
    """
    if len(points) < 2:
        return None
    first, last = points[0], points[-1]
    return {
        "change": net_worth_change(last["value"], first["value"]),
        "high": max(points, key=lambda p: p["value"]),
        "days": (last["day"] - first["day"]).days,
    }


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


def needs_onboarding(assets, debts, goal, done):
    """Das Onboarding sehen nur neue Nutzer: noch keine Daten und noch nicht durchlaufen."""
    return not done and not assets and not debts and goal is None


# Zwischenziele auf dem Weg zum Sparziel (Anteil am Zielbetrag)
MILESTONES = (0.25, 0.5, 0.75)


def goal_milestones(current, target):
    """Die Meilensteine mit Betrag und ob sie schon erreicht sind.

    Beispiel bei Ziel 12.000 €: 25 % = 3.000 €, 50 % = 6.000 €, 75 % = 9.000 €.
    """
    return [
        {"percent": share, "amount": target * share, "reached": current >= target * share}
        for share in MILESTONES
    ]


def months_saved(current, target, old_rate, new_rate):
    """Wie viele Monate man mit new_rate früher am Ziel ist als mit old_rate.

    Negativ heißt: man braucht länger. None, wenn eine der beiden Raten nie ans Ziel
    führt (Sparrate 0), denn dann gibt es keine sinnvolle Differenz.
    """
    old_months = months_to_goal(current, target, old_rate)
    new_months = months_to_goal(current, target, new_rate)
    if old_months is None or new_months is None:
        return None
    return old_months - new_months


def month_start(today, months_ahead):
    """Der 1. des Monats, der `months_ahead` Monate nach `today` liegt (negativ: davor).

    month_start(date(2026, 11, 17), 2) -> date(2027, 1, 1)
    """
    year, month_index = divmod(today.year * 12 + today.month - 1 + months_ahead, 12)
    return date(year, month_index + 1, 1)


def months_until(today, deadline):
    """Wie viele Monatsraten passen noch bis zum Zieldatum? Gezählt wird von Monat zu Monat.

    Heute 17.11.2026, Ziel 1.11.2027 -> 12 (Dezember bis November). Vorbei -> 0.
    """
    months = (deadline.year - today.year) * 12 + (deadline.month - today.month)
    return max(months, 0)


def goal_plan(current, target, monthly_rate, deadline, today):
    """Was bedeutet das Zieldatum für die Sparrate?

    Ergebnis:
    - months_left:  Monate bis zum Datum
    - needed_rate:  so viel muss man pro Monat sparen (None, wenn das Datum vorbei ist)
    - on_track:     reicht die eigene Sparrate?
    - months_late:  wie viele Monate man mit der eigenen Rate zu spät ist
                    (0 = pünktlich, None = mit Rate 0 nie)
    """
    months_left = months_until(today, deadline)
    needed = required_monthly_rate(current, target, months_left)
    reached = current >= target
    if reached:
        needed = 0.0
    months_needed = months_to_goal(current, target, monthly_rate)
    if months_needed is None:
        months_late = None
    else:
        months_late = max(months_needed - months_left, 0)
    return {
        "months_left": months_left,
        "needed_rate": needed,
        "on_track": reached or (needed is not None and monthly_rate >= needed),
        "months_late": months_late,
    }


def average_monthly_saving(savings, today, months=3):
    """Was laut Sparbuch im Schnitt pro Monat übrig blieb, über die letzten `months`
    abgeschlossenen Monate (der laufende Monat zählt nicht, er ist ja noch nicht vorbei).

    None, wenn das Sparbuch in diesen Monaten keinen einzigen Eintrag hat.
    """
    by_month = savings_by_month(savings)
    keys = last_months(today, months + 1)[:-1]  # ohne den laufenden Monat
    if not any(key in by_month for key in keys):
        return None
    return sum(by_month.get(key, {"net": 0})["net"] for key in keys) / months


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
        # max(0, ...): bei negativem Spargeld bleibt der Balken leer statt negativ
        progress = max(0.0, (value - threshold) / (next_threshold - threshold))

    return {
        "number": index + 1,
        "name": name,
        "emoji": emoji,
        "threshold": threshold,
        "next_threshold": next_threshold,
        "next_name": None if is_max else LEVELS[index + 1][1],
        "next_emoji": None if is_max else LEVELS[index + 1][2],
        "progress": progress,
    }


# ---------------------------------------------------------------------------
# Zeitreise: Wie könnte dein Spargeld in einigen Jahren aussehen?
# ---------------------------------------------------------------------------

# Startwerte für die Annahmen. Der Nutzer kann sie ändern. Das sind Rechenbeispiele, keine Prognosen.
DEFAULT_ASSUMPTIONS = {"annual_return": 5.0, "inflation": 2.0, "into_depot": True, "birth_year": None}
MAX_YEARS = 40


def monthly_factor(annual_percent):
    """Womit man jeden Monat malnimmt, damit nach 12 Monaten genau annual_percent dazukommen.

    Bei 5 % ist das nicht 1 + 0,05 / 12, sondern die 12. Wurzel aus 1,05. Sonst käme durch den
    Zinseszins im Jahr etwas mehr als 5 % heraus.
    """
    return (1 + annual_percent / 100) ** (1 / 12)


def simulate_future(assets, debts, monthly_rate, annual_return, months, into_depot=True):
    """Spielt die nächsten `months` Monate durch und gibt für jeden Monat den Stand zurück.

    Regeln, bewusst einfach und vorsichtig:
    - Nur das Depot wächst mit der angenommenen Rendite. Bankkonto und Krypto bleiben gleich
      (für Krypto kann niemand seriös eine Rendite annehmen).
    - Die Sparrate kommt am Monatsende dazu, je nach into_depot ins Depot oder aufs Konto.
    - Die Schulden bleiben, wie sie sind, und werden wie überall vom Spargeld abgezogen.

    Jeder Eintrag: month, depot, bank, total (Spargeld), paid_in (Startwert plus eigene Raten)
    und gains (was die Rendite dazugetan hat). Eintrag 0 ist heute.
    """
    by_category = totals_by_category(assets)
    depot, bank = by_category.get("Depot", 0.0), by_category.get("Bankkonto", 0.0)
    fixed = by_category.get("Krypto", 0.0) - total_debts(debts)  # ändert sich nicht
    start = depot + bank + fixed
    factor = monthly_factor(annual_return)

    points = []
    for month in range(months + 1):
        if month > 0:
            depot *= factor
            if into_depot:
                depot += monthly_rate
            else:
                bank += monthly_rate
        total = depot + bank + fixed
        paid_in = start + monthly_rate * month
        points.append({"month": month, "depot": depot, "bank": bank, "total": total,
                       "paid_in": paid_in, "gains": total - paid_in})
    return points


def first_month_reaching(points, amount):
    """Der erste Monat, in dem das Spargeld `amount` erreicht, oder None, wenn es nicht so weit kommt."""
    return next((p["month"] for p in points if p["total"] >= amount), None)


def future_levels(points):
    """Welche neuen Level in der Zeitreise kommen: Liste von (Levelnummer, Monat)."""
    now = get_level(points[0]["total"])["number"]
    arrivals = []
    for number, (threshold, _, _) in enumerate(LEVELS, start=1):
        month = first_month_reaching(points, threshold)
        if number > now and month is not None:
            arrivals.append((number, month))
    return arrivals


def future_assets(assets, point):
    """Die Vermögenswerte, wie sie das Zimmer in der Zukunft zeigt: Depot und Bankkonto mit den
    Werten aus der Zeitreise, alles andere unverändert."""
    kept = [a for a in assets if a["category"] not in ("Depot", "Bankkonto")]
    grown = [{"name": c, "category": c, "value": v}
             for c, v in (("Depot", point["depot"]), ("Bankkonto", point["bank"])) if v > 0]
    return kept + grown


def purchasing_power(amount, inflation, months):
    """Was ein Betrag in `months` Monaten nach heutigen Preisen wert ist (Inflation herausgerechnet)."""
    return amount / monthly_factor(inflation) ** months


VOLATILITY = 15.0          # übliche Schwankung eines breiten Aktien-ETFs in % pro Jahr (grobe Annahme)
SIMULATION_RUNS = 2_000


def simulate_range(assets, debts, monthly_rate, annual_return, months, into_depot=True,
                   volatility=VOLATILITY, runs=SIMULATION_RUNS):
    """Glück und Pech: dieselbe Rechnung wie simulate_future, aber mit schwankenden Kursen.

    Eine Monte-Carlo-Simulation: Wir spielen die Zukunft 2.000-mal durch. In jedem Durchlauf bekommt
    jeder Monat eine zufällige Rendite, im langjährigen Mittel die angenommene. Danach sortieren wir
    die Ergebnisse. Der Zufall startet immer gleich (fester seed), damit die Zahlen beim nächsten
    Laden nicht springen und die Tests verlässlich sind.

    Ergebnis pro Monat (Listen, Eintrag 0 ist heute): low (10 % der Durchläufe liegen darunter),
    middle (die Mitte), high (10 % liegen darüber) und ahead (Anteil der Durchläufe mit mehr Geld,
    als man eingezahlt hat).
    """
    by_category = totals_by_category(assets)
    rest = by_category.get("Bankkonto", 0.0) + by_category.get("Krypto", 0.0) - total_debts(debts)
    depot = np.full(runs, by_category.get("Depot", 0.0))
    paid_in = depot[0] + rest
    random = np.random.default_rng(seed=1)
    drift, swing = math.log(monthly_factor(annual_return)), volatility / 100 / math.sqrt(12)

    result = {"low": [], "middle": [], "high": [], "ahead": []}
    for month in range(months + 1):
        if month > 0:
            depot = depot * np.exp(random.normal(drift, swing, runs))
            paid_in += monthly_rate
            if into_depot:
                depot = depot + monthly_rate
            else:
                rest += monthly_rate
        low, middle, high = np.percentile(depot, [10, 50, 90]) + rest
        for key, value in zip(result, (low, middle, high, np.mean(depot + rest > paid_in))):
            result[key].append(float(value))
    return result


def cost_of_waiting(assets, debts, monthly_rate, annual_return, months, wait_months):
    """Wie viel am Ende fehlt, wenn man mit der Sparrate erst in wait_months Monaten anfängt.

    Ergebnis: {"less": so viel weniger am Ende, "own": davon nicht eingezahlte Raten,
    "growth": davon entgangene Rendite}. Die Rate geht dabei ins Depot.
    """
    wait_months = min(wait_months, months)
    now = simulate_future(assets, debts, monthly_rate, annual_return, months)[-1]["total"]
    idle = simulate_future(assets, debts, 0, annual_return, months)[-1]["total"]
    # Nur die Raten für sich betrachtet: später angefangen heißt, sie laufen wait_months kürzer.
    later = simulate_future([], [], monthly_rate, annual_return, months - wait_months)[-1]["total"]
    less = now - idle - later
    own = monthly_rate * wait_months
    return {"less": less, "own": own, "growth": less - own}


# ---------------------------------------------------------------------------
# Wünsche: erst nachdenken, dann kaufen
# ---------------------------------------------------------------------------

WISH_WAIT_DAYS = 30        # so lange überlegt man, bevor man entscheidet
WISH_FUTURE_YEARS = 10     # Zeitraum für "was wäre aus dem Geld geworden?"


def purchase_check(price, saved, goal, annual_return, hourly_wage=0):
    """Was ein Kauf wirklich kostet, nicht nur in Euro.

    - saving_days:  so viele Tage sparst du für diesen Betrag (None ohne Sparrate)
    - delays_goal:  ob der Kauf dein Sparziel nach hinten schiebt. Die Verschiebung ist genau
                    saving_days lang, weil du den Betrag noch einmal ansparen musst.
    - goal_share:   Anteil des Preises am Sparziel (None ohne Ziel)
    - work_hours:   Arbeitsstunden für den Preis (None ohne Stundenlohn)
    - future_value: was der Betrag bei der angenommenen Rendite in 10 Jahren wert wäre
    - level_before, level_after: Level mit und ohne den Kauf
    """
    rate = goal["monthly_rate"] if goal else 0
    return {
        "saving_days": math.ceil(price / rate * 365 / 12) if rate > 0 else None,
        "delays_goal": bool(goal) and saved - price < goal["target"],
        "goal_share": price / goal["target"] if goal else None,
        "work_hours": price / hourly_wage if hourly_wage > 0 else None,
        "future_value": price * (1 + annual_return / 100) ** WISH_FUTURE_YEARS,
        "level_before": get_level(saved)["number"],
        "level_after": get_level(saved - price)["number"],
    }


def wish_wait(wish, today):
    """Stand der Bedenkzeit: {"days_left": Tage bis zur Entscheidung, "progress": 0 bis 1}."""
    waited = max((today - wish["added"]).days, 0)
    return {"days_left": max(WISH_WAIT_DAYS - waited, 0), "progress": min(waited / WISH_WAIT_DAYS, 1.0)}


def thought_through(wish):
    """True, wenn über einen Wunsch erst nach der vollen Bedenkzeit entschieden wurde."""
    return wish["decided"] is not None and (wish["decided"] - wish["added"]).days >= WISH_WAIT_DAYS


def wishes_summary(wishes):
    """Zahlen zur Wunschliste: offene Wünsche und was durch Verzicht nicht ausgegeben wurde."""
    def pick(status):
        return [w for w in wishes if w["status"] == status]
    return {
        "open": len(pick("open")),
        "open_total": sum(w["price"] for w in pick("open")),
        "skipped": len(pick("skipped")),
        "skipped_total": sum(w["price"] for w in pick("skipped")),
        "bought": len(pick("bought")),
        "bought_total": sum(w["price"] for w in pick("bought")),
    }


def format_duration(days):
    """Tage gut lesbar: 26 -> '26 Tage', 90 -> 'rund 3 Monate', 800 -> 'rund 2,2 Jahre'."""
    if days < 60:
        return "1 Tag" if days == 1 else f"{days} Tage"
    if days < 730:
        return f"rund {round(days / (365 / 12))} Monate"
    return f"rund {days / 365:.1f} Jahre".replace(".", ",")


# --- Jahresrückblick ----------------------------------------------------------
def recap_year(today, savings):
    """Welches Jahr zeigt der Rückblick? Im Januar das vergangene, sonst das laufende.

    None, wenn es in dem Jahr keine Einträge im Sparbuch gibt.
    """
    year = today.year - 1 if today.month == 1 else today.year
    return year if any(entry["day"].year == year for entry in savings) else None


# Spartypen: (Schlüssel, Emoji, Name, Beschreibung). Welcher passt, entscheidet saver_type.
SAVER_TYPES = {
    "marathon": ("🏃", "Marathon", "Monat für Monat, ohne Pause. So entsteht Vermögen."),
    "comeback": ("🔥", "Comeback", "Ein Monat ging ins Minus. Du hast danach einfach weitergemacht."),
    "adlerauge": ("🦅", "Adlerauge", "Du kaufst nicht aus dem Bauch heraus. Du überlegst erst."),
    "sprint": ("⚡", "Sprint", "Ein starker Monat hat den Großteil geschafft."),
    "start": ("🌱", "Startklar", "Der Anfang ist gemacht. Der ist am schwersten."),
}


def saver_type(nets, thoughtful):
    """Der Spartyp aus den Monatssalden (in Reihenfolge). Die erste passende Regel gewinnt."""
    run = longest = 0
    comeback = after_minus = False
    for net in nets:
        run = run + 1 if net > 0 else 0
        longest = max(longest, run)
        after_minus = after_minus or net < 0
        comeback = comeback or (after_minus and run >= 3)
    total = sum(net for net in nets if net > 0)
    if longest >= 6:
        return "marathon"
    if comeback:
        return "comeback"
    if thoughtful:
        return "adlerauge"
    if total > 0 and max(nets) > total / 2 and sum(net > 0 for net in nets) > 1:
        return "sprint"
    return "start"


def year_recap(year, today, savings, wishes):
    """Alle Zahlen für den Jahresrückblick.

    months enthält jeden Monat bis heute (im laufenden Jahr) als (Schlüssel, Saldo), auch die leeren.
    """
    by_month = savings_by_month(savings)
    last = today.month if year == today.year else 12
    months = [(key, by_month.get(key, {"net": 0.0})["net"]) for key in (f"{year:04d}-{m:02d}" for m in range(1, last + 1))]
    decided = [w for w in wishes if w["decided"] and w["decided"].year == year]
    thoughtful = [w for w in decided if thought_through(w)]
    skipped = [w for w in decided if w["status"] == "skipped"]
    in_year = [entry for entry in savings if entry["day"].year == year and entry["day"] <= today]
    return {
        "year": year,
        "months": months,
        "saved": sum(net for _, net in months),
        "paid_in": sum(by_month[key]["in"] for key, _ in months if key in by_month),
        "months_plus": sum(net > 0 for _, net in months),
        "best": max(months, key=lambda month: month[1]),
        "longest": longest_streak(in_year),
        "thoughtful": len(thoughtful),
        "skipped": len(skipped),
        "skipped_total": sum(w["price"] for w in skipped),
        "type": saver_type([net for _, net in months], len(thoughtful)),
    }


# --- Abo-Check ----------------------------------------------------------------
CYCLES = {"monthly": "pro Monat", "yearly": "pro Jahr"}


def monthly_cost(subscription):
    """Was ein Abo im Monat kostet, auch wenn es jährlich abgebucht wird."""
    return subscription["amount"] / (12 if subscription["cycle"] == "yearly" else 1)


def subscription_totals(subscriptions):
    """Summen pro Monat: {"active": laufende, "cancelled": gekündigte Abos}."""
    return {
        "active": sum(monthly_cost(s) for s in subscriptions if not s["cancelled"]),
        "cancelled": sum(monthly_cost(s) for s in subscriptions if s["cancelled"]),
    }


def redirect_to_savings(monthly, saved, goal, annual_return):
    """Was wäre, wenn ein Monatsbetrag statt ins Abo ins Sparen ginge?

    - future_value:  Wert nach 10 Jahren im Depot bei der angenommenen Rendite
    - months_sooner: so viele Monate früher am Sparziel (None ohne Ziel oder ohne Sparrate)
    """
    sooner = months_saved(saved, goal["target"], goal["monthly_rate"], goal["monthly_rate"] + monthly) if goal else None
    return {"future_value": simulate_future([], [], monthly, annual_return, WISH_FUTURE_YEARS * 12)[-1]["total"],
            "months_sooner": sooner}


# Ab diesem Betrag auf dem Bankkonto gibt es das Abzeichen "Notgroschen".
EMERGENCY_FUND = 1_000


def get_badges(assets, debts, goal, streak_months=0, savings=(), wishes=()):
    """Abzeichen, die man freischalten kann. Belohnt wird Sparen, nie das Kaufen von Dingen.

    Jedes Abzeichen ist ein dict mit:
    key (feste Kennung), emoji, title, desc (was man geschafft hat),
    hint (wie man es bekommt) und unlocked (True/False).
    """
    progress = goal_progress(savings_total(assets, debts), goal["target"]) if goal else 0.0
    on_account = totals_by_category(assets).get("Bankkonto", 0)
    rate = goal["monthly_rate"] if goal else 0
    rate_reached = rate > 0 and any(m["net"] >= rate for m in savings_by_month(savings).values())

    def badge(key, emoji, title, desc, hint, unlocked):
        return {"key": key, "emoji": emoji, "title": title, "desc": desc, "hint": hint,
                "unlocked": bool(unlocked)}

    return [
        badge("first_step", "🌱", "Erster Schritt", "Ersten Vermögenswert erfasst",
              "Erfasse deinen ersten Vermögenswert.", len(assets) >= 1),
        badge("emergency_fund", "🛟", "Notgroschen", "1.000 € auf dem Bankkonto",
              "Leg 1.000 € auf dem Bankkonto zurück.", on_account >= EMERGENCY_FUND),
        badge("month_goal", "📅", "Monatsziel", "In einem Monat die Sparrate geschafft",
              "Erreiche in einem Monat deine Sparrate (Tab „Sparen“).", rate_reached),
        badge("goal_set", "🎯", "Ziel gesetzt", "Ein Sparziel festgelegt",
              "Lege im Tab „Sparziel“ ein Ziel fest.", goal is not None),
        badge("halfway", "⚡", "Halbzeit", "50 % des Sparziels erreicht",
              "Erreiche die Hälfte deines Sparziels.", progress >= 0.5),
        badge("goal_reached", "🏆", "Ziel erreicht", "Sparziel geschafft",
              "Erreiche dein Sparziel.", goal is not None and progress >= 1.0),
        badge("streak", "🔥", "Dranbleiber", "3 Monate in Folge gespart",
              "Spare 3 Monate hintereinander etwas (Tab „Sparen“).", streak_months >= 3),
        # Zählt für beide Entscheidungen: Belohnt wird das Nachdenken, nicht der Verzicht.
        badge("thoughtful", "🧘", "Gut überlegt", "Einen Wunsch 30 Tage überdacht",
              "Setz einen Wunsch auf die Liste und entscheide erst nach 30 Tagen.",
              any(thought_through(w) for w in wishes)),
    ]


def find_new_achievements(level_number, unlocked_keys, seen):
    """Vergleicht den aktuellen Stand mit dem, was der Nutzer schon gefeiert hat.

    seen ist {"level": höchstes gefeiertes Level, "badges": Menge gefeierter Abzeichen}
    oder None, wenn die App das noch nie gespeichert hat. In dem Fall wird nichts gefeiert,
    sonst gäbe es beim ersten Start nach einem Update für alles Alte eine Feier.

    Gibt {"level": neues Level oder None, "badges": Liste neuer Abzeichen-Keys} zurück.
    Gefeiert wird nur ein neuer Rekord: Fällt das Level durch Schulden und steigt wieder,
    gibt es keine zweite Feier.
    """
    if seen is None:
        return {"level": None, "badges": []}
    new_level = level_number if level_number > seen["level"] else None
    new_badges = [key for key in unlocked_keys if key not in seen["badges"]]
    return {"level": new_level, "badges": new_badges}
