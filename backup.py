"""Datensicherung: alle Daten als JSON-Datei speichern und wieder einlesen.

Deine Daten liegen in einer einzigen Datei auf einem einzigen Rechner. Ist die Festplatte kaputt,
wäre alles weg. Mit der Sicherung kannst du sie woanders ablegen oder auf einen neuen Rechner umziehen.

Eine Datei von außen ist nie vertrauenswürdig: Sie kann beschädigt, von Hand geändert oder etwas ganz
anderes sein. Deshalb prüft parse() alles, BEVOR etwas gespeichert wird: Tabellen, Spalten, Typen,
Datumsangaben, Kategorien und Einstellungen. Erst wenn alles stimmt, ersetzt restore() die Daten, in einer
einzigen Transaktion. Der alte Stand wird vorher als eigene Datei aufgehoben.
"""

import json
import math
import sqlite3
from contextlib import closing
from datetime import date, datetime
from pathlib import Path

import db
import logic

APP = "levelup-finanzen"
VERSION = 1
MAX_BYTES = 5_000_000
TABLES = ["assets", "debts", "goal", "savings", "wishes", "subscriptions", "net_worth_history", "settings"]
DATE_COLUMNS = {"day", "added", "decided", "deadline", "cancelled"}
CATEGORIES = {"assets": logic.CATEGORIES, "debts": logic.DEBT_CATEGORIES}


class BackupError(ValueError):
    """Die Datei lässt sich nicht einlesen. Der Text ist für den Nutzer gedacht."""


def _number(value, low, high):
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(value) and low <= value <= high)


def _texts(value):
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


def _is_date(value):
    try:
        return isinstance(value, str) and date.fromisoformat(value).isoformat() == value
    except ValueError:
        return False


def _assumptions_ok(value):
    checks = {
        "annual_return": lambda v: _number(v, 0, 10), "inflation": lambda v: _number(v, 0, 10),
        "into_depot": lambda v: isinstance(v, bool),
        "birth_year": lambda v: v is None or (isinstance(v, int) and _number(v, 1920, date.today().year)),
    }
    return isinstance(value, dict) and all(k in checks and checks[k](v) for k, v in value.items())


# Jede bekannte Einstellung mit ihrer Prüfung. Unbekannte lehnen wir ab.
SETTINGS = {
    "onboarding_done": lambda v: isinstance(v, bool),
    "achievements_seen": lambda v: (isinstance(v, dict) and _number(v.get("level"), 0, len(logic.LEVELS))
                                    and _texts(v.get("badges")) and _texts(v.get("pets", []))),
    "assumptions": _assumptions_ok,
    "hourly_wage": lambda v: _number(v, 0, 1000),
    "figure": lambda v: isinstance(v, dict) and all(isinstance(x, str) for x in v.values()),
    "last_backup": _is_date,
}


def export_json(path, today=None):
    """Alle Tabellen als JSON-Text."""
    with closing(sqlite3.connect(path)) as conn:
        conn.row_factory = sqlite3.Row
        tables = {table: [dict(row) for row in conn.execute(f"SELECT * FROM {table}")] for table in TABLES}
    content = {"app": APP, "version": VERSION, "created": (today or date.today()).isoformat(), "tables": tables}
    return json.dumps(content, ensure_ascii=False, indent=1)


def _schema():
    """Spalten je Tabelle: {Tabelle: {Spalte: (Typ, Pflicht)}}, gelesen aus einer leeren Datenbank.
    So steht der Aufbau nur an einer Stelle, nämlich in db.init_db."""
    with closing(_empty_database()) as conn:
        return {table: {row[1]: (row[2], bool(row[3] or row[5])) for row in conn.execute(f"PRAGMA table_info({table})")}
                for table in TABLES}


def _empty_database():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    db.create_tables(conn)
    return conn


def _check_row(table, row, columns, where):
    if not isinstance(row, dict) or not set(row) <= set(columns):
        raise BackupError(f"{where}: unbekannter Aufbau.")
    for column, (kind, required) in columns.items():
        if column not in row:
            continue  # fehlt etwas Wichtiges, meldet sich gleich die Datenbank
        value = row[column]
        if value is None:
            valid = not required
        elif kind == "TEXT":
            valid = isinstance(value, str)
        elif kind == "INTEGER":
            valid = isinstance(value, int) and _number(value, 0, 2**53)
        else:
            valid = _number(value, -1e12, 1e12)
        if valid and value is not None and column in DATE_COLUMNS:
            valid = _is_date(value)
        if valid and column == "category":
            valid = value in CATEGORIES[table]
        if not valid:
            raise BackupError(f"{where}: ungültiger Wert bei „{column}“.")
    if table == "settings":
        try:
            valid = row.get("key") in SETTINGS and SETTINGS[row["key"]](json.loads(row.get("value")))
        except (TypeError, ValueError):
            valid = False
        if not valid:
            raise BackupError(f"{where}: ungültige Einstellung.")


def _insert(conn, tables):
    for table in TABLES:
        for row in tables.get(table, []):
            # Die Spaltennamen sind zu diesem Zeitpunkt gegen das Schema geprüft, die Werte laufen über ?.
            marks = ", ".join("?" * len(row))
            conn.execute(f"INSERT INTO {table} ({', '.join(row)}) VALUES ({marks})", list(row.values()))


def parse(raw):
    """Prüft den Inhalt einer Sicherung (bytes) und gibt {"created", "tables"} zurück, sonst BackupError."""
    if len(raw) > MAX_BYTES:
        raise BackupError("Die Datei ist zu groß für eine Sicherung.")
    try:
        content = json.loads(raw.decode("utf-8-sig"))
    except (UnicodeDecodeError, ValueError, RecursionError):
        raise BackupError("Das ist keine lesbare Sicherungsdatei.") from None
    if not isinstance(content, dict) or content.get("app") != APP:
        raise BackupError("Diese Datei stammt nicht aus LevelUp Finanzen.")
    if content.get("version") != VERSION:
        raise BackupError("Die Sicherung stammt aus einer anderen Version der App.")
    tables = content.get("tables")
    if not isinstance(tables, dict) or not set(tables) <= set(TABLES) or not _is_date(content.get("created")):
        raise BackupError("Die Sicherung ist unvollständig oder verändert.")

    schema = _schema()
    for table, rows in tables.items():
        if not isinstance(rows, list):
            raise BackupError("Die Sicherung ist unvollständig oder verändert.")
        for number, row in enumerate(rows, start=1):
            _check_row(table, row, schema[table], f"{table}, Eintrag {number}")
    # Generalprobe in einer Datenbank im Arbeitsspeicher: Dort greifen auch alle CHECK-Regeln.
    with closing(_empty_database()) as conn:
        try:
            _insert(conn, tables)
        except sqlite3.Error:
            raise BackupError("Die Sicherung enthält ungültige oder doppelte Einträge.") from None
    return {"created": date.fromisoformat(content["created"]), "tables": tables}


def restore(path, tables, now=None):
    """Ersetzt alle Daten durch die geprüften Tabellen. Gibt die Datei mit dem alten Stand zurück."""
    path = Path(path)
    now = now or datetime.now()
    old = path.with_name(f"{path.stem}-vor-import-{now:%Y%m%d-%H%M%S-%f}{path.suffix}")
    with closing(sqlite3.connect(path)) as conn:
        with closing(sqlite3.connect(old)) as copy:
            conn.backup(copy)
        with conn:  # eine Transaktion: Geht etwas schief, bleibt alles beim Alten
            for table in TABLES:
                conn.execute(f"DELETE FROM {table}")
            _insert(conn, tables)
    return old
