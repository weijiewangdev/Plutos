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
- **Lokale Speicherung** in einer SQLite-Datei (`finanzen.db`)

## Funktionen (Etappe 2): KI-Finanzassistent

- Neuer Tab **🤖 Assistent** mit Chat. Fragen in normaler Sprache, z. B.
  „Wie lange brauche ich noch bis 50.000 €?“ oder „Wie ist mein Vermögen verteilt?“
- Läuft über die Claude API (Modell `claude-opus-5-5`, Python-SDK `anthropic`)
- Claude bekommt zu jeder Frage den aktuellen Datenstand aus der App
- **Alle Zahlen rechnet `logic.py`**, nicht das Sprachmodell. Unter jeder Antwort zeigt
  „🧮 So hat die App gerechnet“, welche Rechnung gelaufen ist
- Antwortet auf Deutsch, freundlich und **ohne konkrete Anlageempfehlungen**
- Der Chatverlauf bleibt erhalten, bis du die Seite neu lädst oder „Chat leeren“ klickst

## API-Key einrichten

1. Erstelle einen API-Key unter https://platform.claude.com/settings/keys
2. Kopiere `.env.example` nach `.env` und trage den Key ein:
   ```
   ANTHROPIC_API_KEY=sk-ant-...
   ```
3. App neu starten

`.env` steht in `.gitignore` und kommt nie ins Repo. Ohne Key funktioniert die App
ganz normal, nur der Assistent zeigt dann eine Anleitung statt des Chats.

**Datenschutz:** Wenn du den Assistenten nutzt, werden deine erfassten Vermögenswerte
(Name, Kategorie, Wert), dein Sparziel und deine Frage an die Claude API von Anthropic
gesendet. Ohne Nutzung des Assistenten verlässt nichts deinen Rechner.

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
| `app.py` | Die Oberfläche: Formulare, Kennzahlen, Diagramm, Fortschrittsbalken, Abzeichen, Chat |
| `logic.py` | Reine Rechenlogik: Summen, Monate bis zum Ziel, nötige Sparrate, Level, Abzeichen, Euro-Formatierung |
| `db.py` | Datenbankzugriff: Tabellen anlegen, Vermögen speichern, lesen und löschen, Sparziel speichern |
| `assistant.py` | KI-Anbindung: Systemprompt, Datenkontext, Rechen-Tools, Aufruf der Claude API, Fehlermeldungen |
| `.streamlit/config.toml` | Farben und Theme der App |
| `.env.example` | Vorlage für die `.env`-Datei mit dem API-Key |

Die Python-Dateien sind bewusst getrennt: `app.py` weiß nichts von SQL oder der API,
und `logic.py` weiß nichts von Streamlit, der Datenbank oder der KI. So kann man jeden
Teil für sich verstehen, testen und später austauschen.

## Wie der Assistent funktioniert

```
Frage im Chat
   │
   ▼
assistant.py baut eine Nachricht:  <finanzdaten>{JSON aus logic.py}</finanzdaten> + Frage
   │
   ▼
Claude API ──► braucht Claude eine Rechnung? ──ja──► Tool-Aufruf, z. B.
   │                                                 berechne_monate_bis_betrag(50000, 250)
   │                                                        │
   │                                    assistant.py rechnet mit logic.py
   │                                                        │
   │◄────────────────────── Ergebnis zurück an Claude ◄─────┘
   ▼
Claude formuliert die Antwort mit genau diesen Zahlen
```

- **Datenkontext:** Bei jeder Frage geht ein frischer JSON-Block mit Nettovermögen,
  Kategorien samt Anteil, allen Vermögenswerten und dem Sparziel (inkl. fehlendem Betrag,
  Fortschritt und Monaten bis zum Ziel) mit. Alle Werte darin berechnet `logic.py`.
- **Tools:** Für Fragen, deren Antwort nicht schon im Kontext steht, hat Claude zwei Werkzeuge:
  `berechne_monate_bis_betrag` (Dauer bis zu einem beliebigen Betrag) und
  `berechne_noetige_sparrate` (Sparrate für einen Betrag in N Monaten). Claude entscheidet,
  wann es sie aufruft; ausgeführt werden sie lokal in Python.
- **Systemprompt:** legt Rolle, Umgang mit den Daten, das Rechenverbot, die Grenze zur
  Anlageberatung und den Stil fest (siehe `SYSTEM_PROMPT` in `assistant.py`).
- **Sicherheitsnetz:** Lehnt das Modell eine Anfrage ab, beantwortet die API sie automatisch
  mit einem Ersatzmodell (`fallbacks="default"`).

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
