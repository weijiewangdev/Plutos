# 🚀 LevelUp Finanzen

Eine gamifizierte Finanz-App für junge Anleger, gebaut mit Python und Streamlit.
Du erfasst dein Vermögen, siehst, wie es sich auf Kategorien verteilt, setzt dir ein
Sparziel und steigst dabei Level auf und sammelst Abzeichen.

## Funktionen (Etappe 1)

- **Vermögen erfassen:** Name, Kategorie und aktueller Wert. Kategorien: Bankkonto, Depot,
  Krypto, Sammelkarten, Sneaker, Kleidung, Collectibles, Auto
- **Nettovermögen** gesamt und pro Kategorie, mit Donut-Diagramm
- **Sparziel:** Zielbetrag und monatliche Sparrate eingeben. Die App berechnet, wie viele
  Monate es noch dauert und in welchem Monat du das Ziel erreichst, und zeigt einen
  Fortschrittsbalken
- **Gamification:** 7 Level (vom Sparschwein-Rookie bis zum Six-Figure-Champion) und 6 Abzeichen
- **Lokale Speicherung** in einer SQLite-Datei (`finanzen.db`). Nichts verlässt deinen Rechner

## Installation und Start

Voraussetzung: Python 3.10 oder neuer.

```bash
python -m venv .venv
```

Umgebung aktivieren (Windows PowerShell):

```bash
.venv\Scripts\Activate.ps1
```

(macOS/Linux: `source .venv/bin/activate`)

```bash
pip install -r requirements.txt
```

```bash
streamlit run app.py
```

Die App öffnet sich unter http://localhost:8501.

## Projektaufbau

| Datei | Aufgabe |
|---|---|
| `app.py` | Die Oberfläche: Formulare, Kennzahlen, Diagramm, Fortschrittsbalken, Abzeichen |
| `logic.py` | Reine Rechenlogik: Summen, Monate bis zum Ziel, Level, Abzeichen, Euro-Formatierung |
| `db.py` | Datenbankzugriff: Tabellen anlegen, Vermögen speichern, lesen und löschen, Sparziel speichern |
| `.streamlit/config.toml` | Farben und Theme der App |

Die drei Python-Dateien sind bewusst getrennt: `app.py` weiß nichts von SQL, und `logic.py`
weiß nichts von Streamlit oder der Datenbank. So kann man jeden Teil für sich verstehen,
testen und später austauschen.

## Wie die Berechnung funktioniert

- **Nettovermögen** = Summe aller erfassten Werte (Schulden kommen in einer späteren Etappe dazu).
- **Bereits gespart** für das Sparziel = aktuelles Nettovermögen.
- **Monate bis zum Ziel** = (Ziel − Nettovermögen) ÷ Sparrate, **aufgerundet**.
  Beispiel: 5.430 € fehlen, 250 € pro Monat → 21,7 → **22 Monate**.
  Ist das Ziel schon erreicht, sind es 0 Monate. Bei einer Sparrate von 0 € wird es nie erreicht.

## Datenbank

Zwei Tabellen in `finanzen.db`:

- `assets`: `id`, `name`, `category`, `value`, `created_at`
- `goal`: genau eine Zeile (`id = 1`) mit `name`, `target`, `monthly_rate`

Die Datei wird beim ersten Start automatisch angelegt und ist per `.gitignore` vom Repo
ausgeschlossen, damit deine persönlichen Zahlen nicht auf GitHub landen.
Zum Zurücksetzen einfach `finanzen.db` löschen.
