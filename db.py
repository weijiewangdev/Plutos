"""Datenbank-Schicht: Alles, was mit SQLite zu tun hat, passiert in dieser Datei.

Die App selbst (app.py) schreibt nie direkt SQL, sondern ruft nur diese Funktionen auf.
"""

import functools
import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import date
from pathlib import Path

# Die Datenbank ist eine einzelne Datei direkt neben dem Code. Mit der Umgebungsvariable
# FINANZEN_ORDNER liegt sie woanders, z. B. zum Ausprobieren, ohne die echten Daten anzufassen.
DATA_DIR = Path(os.environ.get("FINANZEN_ORDNER") or Path(__file__).parent)
DB_PATH = DATA_DIR / "finanzen.db"


class Database:
    """Alle Funktionen dieser Datei, fest an EINE Datenbank-Datei gebunden.

    Beispiel: data = Database("demo.db"); data.add_asset("ETF", "Depot", 500)
    entspricht add_asset("ETF", "Depot", 500, db_path="demo.db").
    Die App holt sich so ein Objekt pro Durchlauf (echte Daten oder Demo) und benutzt
    nur dieses. Damit kann kein Aufruf aus Versehen in der falschen Datei landen.
    """

    def __init__(self, path):
        self.path = Path(path)

    def __getattr__(self, name):
        # Wird aufgerufen, wenn man z. B. data.get_assets schreibt: Wir holen die gleichnamige
        # Funktion aus diesem Modul und setzen db_path fest auf unsere Datei.
        function = globals().get(name)
        if not callable(function) or name.startswith("_") or name == "Database":
            raise AttributeError(name)
        return functools.partial(function, db_path=self.path)


@contextmanager
def _connect(db_path=None):
    """Öffnet eine Verbindung, speichert am Ende (commit) und schließt sie wieder.

    Benutzung: `with _connect() as conn: ...`
    Ohne db_path wird finanzen.db benutzt.
    Geht innerhalb des with-Blocks etwas schief, wird nichts gespeichert.
    """
    conn = sqlite3.connect(db_path or DB_PATH)
    conn.row_factory = sqlite3.Row  # Zeilen lassen sich dann wie ein dict lesen: row["name"]
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db(db_path=None):
    """Legt die Tabellen an, falls sie noch nicht existieren. Wird bei jedem App-Start aufgerufen."""
    with _connect(db_path) as conn:
        create_tables(conn)


def create_tables(conn):
    """Der Aufbau aller Tabellen, auf einer offenen Verbindung (backup.py prüft damit Sicherungen)."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS assets (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT    NOT NULL,
            category   TEXT    NOT NULL,
            value      REAL    NOT NULL CHECK (value >= 0),
            created_at TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    # Schulden stehen in einer eigenen Tabelle. Der Betrag wird positiv gespeichert,
    # abgezogen wird er erst in logic.net_worth().
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS debts (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT    NOT NULL,
            category   TEXT    NOT NULL,
            amount     REAL    NOT NULL CHECK (amount >= 0),
            created_at TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    # Verlauf: ein Wert pro Tag, damit das Dashboard die Veränderung zeigen kann.
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS net_worth_history (
            day   TEXT PRIMARY KEY,  -- Datum als 'JJJJ-MM-TT'
            value REAL NOT NULL
        )
        """
    )
    # Kleine Einstellungen als Schlüssel/Wert-Paare (Wert als JSON-Text),
    # z. B. welche Erfolge schon gefeiert wurden.
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS settings (
            key   TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )
        """
    )
    # Sparbuch: jede Ein- oder Auszahlung eine Zeile. amount > 0 heißt eingezahlt,
    # amount < 0 heißt entnommen. asset_id ist optional: Ist ein Konto angegeben,
    # wurde der Betrag dort auch gebucht (siehe add_saving).
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS savings (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            day      TEXT    NOT NULL,          -- Datum als 'JJJJ-MM-TT'
            amount   REAL    NOT NULL CHECK (amount <> 0),
            note     TEXT    NOT NULL DEFAULT '',
            asset_id INTEGER                    -- NULL: nicht auf ein Konto gebucht
        )
        """
    )
    # Wunschliste: Dinge, über die man erst nachdenkt. status sagt, wie es ausging.
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS wishes (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT NOT NULL,
            price   REAL NOT NULL CHECK (price > 0),
            added   TEXT NOT NULL,                -- Beginn der Bedenkzeit, 'JJJJ-MM-TT'
            status  TEXT NOT NULL DEFAULT 'open'
                    CHECK (status IN ('open', 'bought', 'skipped')),
            decided TEXT                          -- Tag der Entscheidung, NULL solange offen
        )
        """
    )
    # Laufende Abos. amount gilt pro Monat oder Jahr, je nach cycle.
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS subscriptions (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            name      TEXT NOT NULL,
            amount    REAL NOT NULL CHECK (amount > 0),
            cycle     TEXT NOT NULL CHECK (cycle IN ('monthly', 'yearly')),
            cancelled TEXT                      -- Tag der Kündigung, NULL solange es läuft
        )
        """
    )
    # Es gibt genau ein Sparziel. CHECK (id = 1) verhindert eine zweite Zeile.
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS goal (
            id           INTEGER PRIMARY KEY CHECK (id = 1),
            name         TEXT NOT NULL,
            target       REAL NOT NULL CHECK (target > 0),
            monthly_rate REAL NOT NULL CHECK (monthly_rate >= 0),
            deadline     TEXT          -- optional: bis wann, als 'JJJJ-MM-TT'
        )
        """
    )
    # Ältere Datenbanken haben die Spalte deadline noch nicht. CREATE TABLE IF NOT EXISTS
    # ändert eine bestehende Tabelle nicht, also fügen wir die Spalte nachträglich hinzu
    # (eine kleine "Migration"). Deine gespeicherten Daten bleiben dabei erhalten.
    columns = [row["name"] for row in conn.execute("PRAGMA table_info(goal)")]
    if "deadline" not in columns:
        conn.execute("ALTER TABLE goal ADD COLUMN deadline TEXT")


def add_asset(name, category, value, db_path=None):
    """Speichert einen neuen Vermögenswert."""
    with _connect(db_path) as conn:
        # Die ? sind Platzhalter. SQLite setzt die Werte sicher ein (Schutz vor SQL-Injection).
        conn.execute(
            "INSERT INTO assets (name, category, value) VALUES (?, ?, ?)",
            (name, category, value),
        )


def get_assets(db_path=None):
    """Gibt alle Vermögenswerte als Liste von dicts zurück, die wertvollsten zuerst."""
    with _connect(db_path) as conn:
        rows = conn.execute(
            "SELECT id, name, category, value FROM assets ORDER BY value DESC"
        ).fetchall()
    return [dict(row) for row in rows]


def update_asset(asset_id, name, category, value, db_path=None):
    """Ändert Name, Kategorie und Wert eines bestehenden Vermögenswerts."""
    with _connect(db_path) as conn:
        conn.execute(
            "UPDATE assets SET name = ?, category = ?, value = ? WHERE id = ?",
            (name, category, value, asset_id),
        )


def delete_asset(asset_id, db_path=None):
    """Löscht einen Vermögenswert anhand seiner id."""
    with _connect(db_path) as conn:
        conn.execute("DELETE FROM assets WHERE id = ?", (asset_id,))


def add_debt(name, category, amount, db_path=None):
    """Speichert eine neue Schuld (Betrag positiv, z. B. 1200 für 1.200 € Kredit)."""
    with _connect(db_path) as conn:
        conn.execute(
            "INSERT INTO debts (name, category, amount) VALUES (?, ?, ?)",
            (name, category, amount),
        )


def get_debts(db_path=None):
    """Gibt alle Schulden als Liste von dicts zurück, die größten zuerst."""
    with _connect(db_path) as conn:
        rows = conn.execute(
            "SELECT id, name, category, amount FROM debts ORDER BY amount DESC"
        ).fetchall()
    return [dict(row) for row in rows]


def update_debt(debt_id, name, category, amount, db_path=None):
    """Ändert Name, Art und offenen Betrag einer bestehenden Schuld."""
    with _connect(db_path) as conn:
        conn.execute(
            "UPDATE debts SET name = ?, category = ?, amount = ? WHERE id = ?",
            (name, category, amount, debt_id),
        )


def delete_debt(debt_id, db_path=None):
    """Löscht eine Schuld anhand ihrer id."""
    with _connect(db_path) as conn:
        conn.execute("DELETE FROM debts WHERE id = ?", (debt_id,))


def save_snapshot(day, value, db_path=None):
    """Hält das Nettovermögen eines Tages fest. Pro Tag gibt es nur einen Wert, der letzte zählt."""
    with _connect(db_path) as conn:
        conn.execute(
            """
            INSERT INTO net_worth_history (day, value) VALUES (?, ?)
            ON CONFLICT(day) DO UPDATE SET value = excluded.value
            """,
            (day.isoformat(), value),
        )


def get_last_snapshot_before(day, db_path=None):
    """Der jüngste gespeicherte Wert vor `day` als {'day': date, 'value': float}, oder None."""
    with _connect(db_path) as conn:
        row = conn.execute(
            "SELECT day, value FROM net_worth_history WHERE day < ? ORDER BY day DESC LIMIT 1",
            (day.isoformat(),),
        ).fetchone()
    if row is None:
        return None
    return {"day": date.fromisoformat(row["day"]), "value": row["value"]}


def get_history(db_path=None):
    """Alle gespeicherten Tageswerte des Nettovermögens, der älteste zuerst.

    Ergebnis: [{"day": date(2026, 11, 16), "value": 20860.0}, ...]
    Es gibt nur Tage, an denen die App geöffnet wurde. Lücken sind also normal.
    """
    with _connect(db_path) as conn:
        rows = conn.execute("SELECT day, value FROM net_worth_history ORDER BY day").fetchall()
    return [{"day": date.fromisoformat(row["day"]), "value": row["value"]} for row in rows]


def get_setting(key, default=None, db_path=None):
    """Liest eine Einstellung. Der Wert wird aus JSON zurückverwandelt (Zahl, Liste, dict ...)."""
    with _connect(db_path) as conn:
        row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    return json.loads(row["value"]) if row else default


def set_setting(key, value, db_path=None):
    """Speichert eine Einstellung als JSON-Text."""
    with _connect(db_path) as conn:
        conn.execute(
            """
            INSERT INTO settings (key, value) VALUES (?, ?)
            ON CONFLICT(key) DO UPDATE SET value = excluded.value
            """,
            (key, json.dumps(value)),
        )


def save_goal(name, target, monthly_rate, deadline=None, db_path=None):
    """Speichert das Sparziel. Gibt es schon eins, wird es überschrieben ("Upsert").

    deadline ist optional (ein date): bis wann das Ziel erreicht sein soll.
    """
    with _connect(db_path) as conn:
        conn.execute(
            """
            INSERT INTO goal (id, name, target, monthly_rate, deadline) VALUES (1, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                name = excluded.name,
                target = excluded.target,
                monthly_rate = excluded.monthly_rate,
                deadline = excluded.deadline
            """,
            (name, target, monthly_rate, deadline.isoformat() if deadline else None),
        )


def get_goal(db_path=None):
    """Gibt das Sparziel als dict zurück (deadline als date oder None), oder None ohne Ziel."""
    with _connect(db_path) as conn:
        row = conn.execute(
            "SELECT name, target, monthly_rate, deadline FROM goal WHERE id = 1"
        ).fetchone()
    if row is None:
        return None
    goal = dict(row)
    goal["deadline"] = date.fromisoformat(goal["deadline"]) if goal["deadline"] else None
    return goal


def add_saving(day, amount, note="", asset_id=None, db_path=None):
    """Trägt eine Ein- (amount > 0) oder Auszahlung (amount < 0) ins Sparbuch ein.

    Mit asset_id wird der Betrag zusätzlich auf diesen Vermögenswert gebucht (z. B. Tagesgeld).
    Beides passiert in EINER Transaktion: Entweder klappt beides oder nichts.
    So kann es nie einen Sparbuch-Eintrag ohne passende Kontobewegung geben.
    """
    with _connect(db_path) as conn:
        _insert_saving(conn, day, amount, note, asset_id)


def _insert_saving(conn, day, amount, note, asset_id):
    """Der eigentliche Eintrag, auf einer offenen Verbindung. So kann ihn auch decide_wish
    benutzen und bleibt dabei in derselben Transaktion."""
    conn.execute(
        "INSERT INTO savings (day, amount, note, asset_id) VALUES (?, ?, ?, ?)",
        (day.isoformat(), amount, note, asset_id),
    )
    if asset_id is not None:
        # MAX(0, ...): Ein Vermögenswert kann nicht unter 0 fallen (siehe CHECK in assets).
        conn.execute("UPDATE assets SET value = MAX(0, value + ?) WHERE id = ?", (amount, asset_id))


def get_savings(db_path=None):
    """Alle Sparbuch-Einträge, die neuesten zuerst, mit dem Namen des Kontos (falls gebucht).

    LEFT JOIN: Einträge ohne Konto (oder deren Konto gelöscht wurde) sind trotzdem dabei,
    asset_name ist dann None.
    """
    with _connect(db_path) as conn:
        rows = conn.execute(
            """
            SELECT s.id, s.day, s.amount, s.note, s.asset_id, a.name AS asset_name
            FROM savings s LEFT JOIN assets a ON a.id = s.asset_id
            ORDER BY s.day DESC, s.id DESC
            """
        ).fetchall()
    return [{**dict(row), "day": date.fromisoformat(row["day"])} for row in rows]


def delete_saving(saving_id, db_path=None):
    """Löscht einen Sparbuch-Eintrag. War er auf ein Konto gebucht, wird die Buchung dort
    rückgängig gemacht (wieder in einer Transaktion)."""
    with _connect(db_path) as conn:
        row = conn.execute("SELECT amount, asset_id FROM savings WHERE id = ?", (saving_id,)).fetchone()
        if row is None:
            return
        if row["asset_id"] is not None:
            conn.execute("UPDATE assets SET value = MAX(0, value - ?) WHERE id = ?",
                         (row["amount"], row["asset_id"]))
        conn.execute("DELETE FROM savings WHERE id = ?", (saving_id,))


def add_wish(name, price, added, db_path=None):
    """Setzt einen Wunsch auf die Liste. Mit `added` beginnt die Bedenkzeit."""
    with _connect(db_path) as conn:
        conn.execute("INSERT INTO wishes (name, price, added) VALUES (?, ?, ?)",
                     (name, price, added.isoformat()))


def get_wishes(db_path=None):
    """Alle Wünsche, die ältesten zuerst (bei ihnen ist die Bedenkzeit als Erstes vorbei)."""
    with _connect(db_path) as conn:
        rows = conn.execute(
            "SELECT id, name, price, added, status, decided FROM wishes ORDER BY added, id"
        ).fetchall()
    return [{**dict(row), "added": date.fromisoformat(row["added"]),
             "decided": date.fromisoformat(row["decided"]) if row["decided"] else None} for row in rows]


def decide_wish(wish_id, status, day, book=False, asset_id=None, db_path=None):
    """Hält die Entscheidung fest: status ist "bought" oder "skipped".

    Mit book=True kommt der Betrag ins Sparbuch, beim Verzicht als Einzahlung, beim Kauf als
    Entnahme, auf Wunsch gleich auf ein Konto gebucht. Alles in EINER Transaktion.
    Gibt False zurück, wenn schon entschieden wurde (z. B. bei einem Doppelklick).
    Dann passiert nichts, sonst würde der Betrag zweimal gebucht.
    """
    with _connect(db_path) as conn:
        changed = conn.execute(
            "UPDATE wishes SET status = ?, decided = ? WHERE id = ? AND status = 'open'",
            (status, day.isoformat(), wish_id),
        ).rowcount
        if not changed:
            return False
        if book:
            wish = conn.execute("SELECT name, price FROM wishes WHERE id = ?", (wish_id,)).fetchone()
            skipped = status == "skipped"
            _insert_saving(conn, day, wish["price"] if skipped else -wish["price"],
                           f"{'Verzichtet' if skipped else 'Gekauft'}: {wish['name']}", asset_id)
    return True


def delete_wish(wish_id, db_path=None):
    """Löscht einen Wunsch. Ein Sparbuch-Eintrag dazu bleibt bestehen."""
    with _connect(db_path) as conn:
        conn.execute("DELETE FROM wishes WHERE id = ?", (wish_id,))


def add_subscription(name, amount, cycle, db_path=None):
    """Trägt ein Abo ein. cycle ist "monthly" oder "yearly"."""
    with _connect(db_path) as conn:
        conn.execute("INSERT INTO subscriptions (name, amount, cycle) VALUES (?, ?, ?)", (name, amount, cycle))


def get_subscriptions(db_path=None):
    """Alle Abos, auch gekündigte (cancelled ist dann ein date)."""
    with _connect(db_path) as conn:
        rows = conn.execute("SELECT id, name, amount, cycle, cancelled FROM subscriptions ORDER BY id").fetchall()
    return [{**dict(row), "cancelled": date.fromisoformat(row["cancelled"]) if row["cancelled"] else None}
            for row in rows]


def cancel_subscription(subscription_id, day, raise_rate_by=0, db_path=None):
    """Merkt sich die Kündigung und erhöht auf Wunsch gleich die Sparrate, in EINER Transaktion.

    Gibt False zurück, wenn schon gekündigt war (z. B. Doppelklick). Dann steigt auch die Rate nicht.
    """
    with _connect(db_path) as conn:
        changed = conn.execute("UPDATE subscriptions SET cancelled = ? WHERE id = ? AND cancelled IS NULL",
                               (day.isoformat(), subscription_id)).rowcount
        if changed and raise_rate_by:
            conn.execute("UPDATE goal SET monthly_rate = ROUND(monthly_rate + ?, 2)", (raise_rate_by,))
    return bool(changed)


def delete_subscription(subscription_id, db_path=None):
    """Löscht ein Abo aus der Liste. Eine erhöhte Sparrate bleibt."""
    with _connect(db_path) as conn:
        conn.execute("DELETE FROM subscriptions WHERE id = ?", (subscription_id,))
