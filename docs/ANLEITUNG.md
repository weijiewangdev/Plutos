# Die Anleitung zu LevelUp Finanzen

Diese Anleitung erklärt das ganze Projekt so, dass du es selbst verstehst und im
Bewerbungsgespräch erklären kannst. Sie beginnt mit dem Überblick und geht dann Schicht
für Schicht in die Tiefe. Am Ende stehen typische Fragen aus einem Gespräch mit
Antwortskizzen, ein Glossar und Übungen zum Selbstausprobieren.

**So arbeitest du damit:** Lies Teil 1 und 2 komplett. Danach jeden Teil zusammen mit der
Datei, um die es geht: links die Anleitung, rechts der Code. Mach am Ende die Übungen.
Wer eine Zeile Code selbst geändert und die Wirkung gesehen hat, kann sie erklären.

---

## Inhalt

1. [Das Projekt in zwei Minuten](#1-das-projekt-in-zwei-minuten)
2. [Architektur: Wie die Teile zusammenhängen](#2-architektur-wie-die-teile-zusammenhängen)
3. [Streamlit: Wie die Oberfläche funktioniert](#3-streamlit-wie-die-oberfläche-funktioniert)
4. [Datenbank: db.py](#4-datenbank-dbpy)
5. [Rechenlogik: logic.py](#5-rechenlogik-logicpy)
6. [Der KI-Assistent: assistant.py](#6-der-ki-assistent-assistantpy)
7. [Design und Bedienbarkeit](#7-design-und-bedienbarkeit)
8. [Tests](#8-tests)
9. [Sicherheit und Datenschutz](#9-sicherheit-und-datenschutz)
10. [Git und Arbeitsweise](#10-git-und-arbeitsweise)
11. [Grenzen und Ausbau](#11-grenzen-und-ausbau)
12. [Der Bezug zu Deloitte](#12-der-bezug-zu-deloitte)
13. [Fragen aus dem Gespräch, mit Antwortskizzen](#13-fragen-aus-dem-gespräch-mit-antwortskizzen)
14. [Glossar](#14-glossar)
15. [Übungen](#15-übungen)

---

## 1. Das Projekt in zwei Minuten

### Was ist das?

**LevelUp Finanzen** ist eine Finanz-App für junge Leute. Man trägt ein, was man besitzt
(Girokonto, ETF-Depot, aber auch Sneaker oder Sammelkarten) und was man schuldet. Die App
zeigt das Nettovermögen, wie es sich verteilt und wann man sein Sparziel erreicht. Damit
es motiviert, gibt es Level und Abzeichen wie in einem Spiel. Ein KI-Assistent beantwortet
Fragen zu den eigenen Zahlen.

### Der 30-Sekunden-Pitch (zum Auswendiglernen)

> „Ich habe eine Finanz-App für junge Leute gebaut, mit Python und Streamlit. Man erfasst
> Vermögen und Schulden, setzt sich ein Sparziel und bekommt Level und Abzeichen, damit
> Sparen mehr Spaß macht. Das Spannendste ist der KI-Assistent über die Claude API: Er
> rechnet nicht selbst, sondern ruft meine eigenen, getesteten Rechenfunktionen auf. So
> erfindet die KI keine Zahlen. Er gibt auch bewusst keine Anlageberatung. Dazu gibt es
> rund 230 automatische Tests, ein Designsystem mit heller und dunkler Variante und einen
> Demo-Modus zum Vorführen.“

### Was die App kann

| Bereich | Was man sieht und tut |
|---|---|
| 🏠 Übersicht | Nettovermögen groß, daneben das Spargeld, Veränderung seit gestern, vier Kennzahl-Karten, Level-Leiste, Abzeichen |
| 💰 Vermögen | Einträge in 8 Kategorien, Donut-Diagramm, Kategorie-Kacheln, Bearbeiten und Löschen |
| 💳 Schulden | Kredite, Ratenkäufe usw., ebenfalls bearbeiten und löschen |
| 🎯 Sparziel | Fortschrittsring, Meilensteine bei 25/50/75 %, Zielmonat, „Was wäre, wenn“-Regler |
| 🛒 Wünsche | Kauf-Check (Sparzeit, Arbeitszeit, Wert in 10 Jahren), 30 Tage Bedenkzeit, dann entscheiden |
| 🔁 Abo-Check | Im Tab Sparen: was laufende Abos im Monat, im Jahr und über 10 Jahre kosten |
| 🎨 Figur | Aussehen wählen (Übersicht), Haustiere durch Sparserien freischalten |
| 🎁 Jahresrückblick | Das Sparjahr Seite für Seite, am Ende eine Karte zum Teilen |
| 🔮 Zukunft | Zeitreise bis 40 Jahre: Spargeld mit Rendite und Inflation, das Zimmer und die Figur von dann, dazu die Spanne zwischen Glück und Pech |
| ✨ Assistent | Chat mit Claude, Beispielfragen, Anzeige der Rechnungen, die gelaufen sind |
| Seitenleiste | Demo-Modus mit Beispieldaten, Datensicherung, Hinweis auf Hell/Dunkel |
| Erster Start | Onboarding in drei Schritten |

### Technik auf einen Blick

| Werkzeug | Wofür | Warum genau das |
|---|---|---|
| **Python** | Die ganze App | Verbreitet in Daten und KI, gut lesbar |
| **Streamlit** | Die Oberfläche im Browser | Eine Web-App nur mit Python, ohne HTML/JavaScript-Framework |
| **SQLite** | Speichern der Daten | Eine einzige Datei, kein Server nötig, in Python eingebaut |
| **Claude API** (Anthropic) | Der KI-Assistent | Unterstützt „Tool Use“: Die KI kann eigene Funktionen aufrufen |
| **Plotly** | Das Donut-Diagramm | Interaktive Diagramme, z. B. Werte beim Drüberfahren |
| **pytest** | Automatische Tests | Standard-Testwerkzeug in Python |
| **Git** | Versionsverwaltung | Jeder Entwicklungsschritt ist als Commit nachvollziehbar |

### Starten

```bash
.venv\Scripts\activate
```

```bash
streamlit run app.py
```

Dann öffnet sich die App unter `http://localhost:8501`. Tests laufen mit:

```bash
python -m pytest
```

---

## 2. Architektur: Wie die Teile zusammenhängen

### Das Grundprinzip: Trennung der Zuständigkeiten

Das Wichtigste am Aufbau: **Jede Datei hat genau eine Aufgabe** und weiß nichts von den
Aufgaben der anderen. Das nennt man *Separation of Concerns*.

```
                 ┌──────────────────────────────┐
   Browser  ───► │  app.py   (Oberfläche)       │  zeigt an, nimmt Klicks entgegen
                 └──────┬──────────┬────────────┘
                        │          │
           ┌────────────┘          └─────────────┐
           ▼                                     ▼
 ┌───────────────────┐               ┌───────────────────────┐
 │ db.py (Speichern) │               │ assistant.py (KI)     │──► Claude API
 └─────────┬─────────┘               └──────────┬────────────┘
           ▼                                    │
     finanzen.db                                ▼
     (SQLite-Datei)              ┌──────────────────────────────┐
                                 │ logic.py (Rechnen)           │◄── auch app.py rechnet nur hiermit
                                 └──────────────────────────────┘

   theme.py + styles/app.css  ──► Aussehen (Farben, Abstände, Schrift)
   demo.py                    ──► Beispieldaten in eigener Datei demo.db
   home_scene.py              ──► Pixel-Zimmer auf der Startseite (eigene Komponente)
```

| Datei | Aufgabe | Weiß **nichts** von |
|---|---|---|
| `app.py` | Oberfläche: was man sieht und anklickt | SQL, Details der API |
| `db.py` | Lesen und Schreiben in der Datenbank | Streamlit, KI |
| `logic.py` | Alle Rechnungen (Nettovermögen, Monate bis zum Ziel, Level …) | Streamlit, Datenbank, KI |
| `assistant.py` | Gespräch mit Claude, Rechen-Tools | Streamlit |
| `abo.py` | Zweiter Weg zu Claude über das eigene Abo (nur privat, Teil 6) | Streamlit, Rechenlogik |
| `backup.py` | Sicherung speichern, prüfen, einspielen | Streamlit, KI |
| `character.py` | Figur und Haustiere: Auswahl, Prüfung, Zeichnung | Datenbank, KI |
| `recap_card.py` | Karte zum Jahresrückblick (SVG → PNG) | Datenbank, KI |
| `home_scene.py` | Das Pixel-Zimmer: Grafik und Klicks (Teil 3) | Datenbank, KI |
| `theme.py` | Design-Tokens: Farben, Abstände, Schriften | allem anderen |
| `styles/app.css` | Gestaltung der eigenen Bausteine, nur mit Tokens | Python |
| `demo.py` | Baut die Demo-Datenbank | Oberfläche |
| `tests/` | Prüft alles automatisch | |

**Warum das wichtig ist (und im Gespräch gut ankommt):**

- **Testbar:** `logic.py` kann man testen, ohne die App zu starten oder eine Datenbank zu haben.
- **Austauschbar:** Will man später PostgreSQL statt SQLite, ändert man nur `db.py`.
  Will man eine Handy-App statt Streamlit, bleiben `logic.py`, `db.py` und `assistant.py` gleich.
- **Eine Wahrheit für Zahlen:** Die Oberfläche *und* die KI rechnen mit denselben
  Funktionen aus `logic.py`. Deshalb zeigen Chat und Dashboard immer dieselben Zahlen.

### Was passiert bei einem Klick? (Datenfluss)

Beispiel: Du fügst den Vermögenswert „Jordan 1, Sneaker, 340 €“ hinzu.

1. Du klickst auf **➕ Vermögenswert hinzufügen**. Es öffnet sich ein Dialog (`add_asset_dialog` in `app.py`).
2. Du füllst das Formular aus und klickst **Hinzufügen**.
3. `save_new_asset` prüft, ob ein Name da ist, und ruft `data.add_asset(...)` auf.
4. `db.add_asset` schreibt eine Zeile in die Tabelle `assets`.
5. Eine Erfolgsmeldung („Toast“) wird in `st.session_state["flash"]` gemerkt.
6. `st.rerun()` startet das Skript neu (siehe Teil 3).
7. Beim Neustart lädt `app.py` alle Daten frisch, `logic.py` rechnet Nettovermögen, Level
   und Abzeichen neu. Ist ein neues Abzeichen dazugekommen, gibt es Ballons. 🎈

---

## 3. Streamlit: Wie die Oberfläche funktioniert

### Das wichtigste Konzept: Das Skript läuft bei jedem Klick neu

Streamlit funktioniert anders als die meisten Web-Frameworks: **Bei jeder Interaktion
läuft `app.py` komplett von oben nach unten neu.** Deshalb stehen am Anfang Zeilen wie:

```python
assets = data.get_assets()
total = logic.net_worth(assets, debts)
```

Die Daten werden bei jedem Durchlauf frisch geladen. Das ist einfach zu verstehen und
bei einer kleinen App schnell genug.

### session_state: Das Gedächtnis zwischen den Durchläufen

Wenn alles neu läuft, wie merkt sich die App etwas, z. B. den Chatverlauf? Dafür gibt es
`st.session_state`, ein Wörterbuch, das die Neustarts überlebt (nicht aber das Neuladen der Seite).

Verwendet für: Chatverlauf, aktueller Onboarding-Schritt, Demo-Schalter, hell/dunkel,
und die **Flash-Meldung**:

```python
st.session_state["flash"] = "Gespeichert!"   # vor st.rerun() merken
...
if "flash" in st.session_state:                # im nächsten Durchlauf anzeigen
    st.toast(st.session_state.pop("flash"))
```

Ohne diesen Trick wäre die Meldung weg, weil `st.rerun()` alles neu zeichnet.

### Formulare und Dialoge

- **`st.form`** sammelt mehrere Eingabefelder und schickt sie erst beim Klick auf den
  Button gemeinsam ab. Sonst würde jede Tasteneingabe einen Neustart auslösen.
- **`@st.dialog`** macht aus einer Funktion ein Fenster über der Seite. Alle Tabs folgen
  demselben Muster: oben eine Überschrift mit **einem** Aktions-Button (`section_header`),
  der Button öffnet den Dialog.

### Eine Besonderheit, die einen echten Fehler verursacht hat

Ein Dialog läuft bei Klicks *in ihm* als „Fragment“: Streamlit führt nur die
Dialog-Funktion neu aus, nicht das ganze Skript. Dadurch hat ein Dialog im Demo-Modus
einmal in die **echte** Datenbank geschrieben statt in die Demo-Datenbank. Die Lösung
ist die Klasse `Database` (Teil 4). **Diese Geschichte eignet sich sehr gut fürs
Gespräch** (Frage 6 in Teil 13).

### HTML in Streamlit

Viele Bausteine (Karten, Abzeichen, Fortschrittsring) sind eigenes HTML, eingefügt mit
`st.markdown(..., unsafe_allow_html=True)`. Gestaltet werden sie in `styles/app.css`.
Alles, was vom Nutzer kommt (z. B. der Name eines Eintrags), läuft vorher durch
`html.escape()`. Sonst könnte jemand HTML oder Skripte einschleusen (Teil 9).

### Eigene Komponente: das Pixel-Zimmer (home_scene.py)

Mit `st.markdown` kann man HTML nur *anzeigen*. Ein Klick darauf kommt nicht bei Python an.
Für das Zimmer auf der Startseite braucht es aber genau das: Klick auf die Garage → Dialog
mit deinen Autos. Dafür gibt es die offizielle Komponenten-API `st.components.v2`:

```python
_component = st.components.v2.component("home_scene", html=HTML, css=CSS, js=JS)
result = _component(data={"mode": theme_mode, "rooms": rooms}, key="home_scene",
                    on_room_change=lambda: None)
if result.room:          # nur in dem Durchlauf direkt nach dem Klick gesetzt
    room_dialog(result.room)
```

So läuft ein Klick ab:

1. Python schickt mit `data` die Beträge pro Möbelstück an den Browser.
2. Das JavaScript trägt sie ein (mit `textContent`, nie als HTML) und legt Klick-Handler an.
3. Klick auf ein Möbelstück → `setTriggerValue("room", "garage")`.
4. Streamlit startet das Skript neu; `result.room` ist jetzt `"garage"`, Python öffnet den Dialog.
5. Beim nächsten Neustart ist der Wert wieder `None` (ein „Trigger“, kein dauerhafter Zustand),
   deshalb geht der Dialog nicht ständig neu auf.

Das Bild selbst ist eine SVG aus kleinen Rechtecken: Jedes `<rect>` ist ein „Pixel“ im Raster
192 × 108. `shape-rendering="crispEdges"` hält die Kanten beim Vergrößern scharf. Über jedem
Möbelstück liegt ein unsichtbarer `<button>`, damit man es auch mit der Tastatur erreicht.
Welche Kategorien in welches Möbelstück gehören, steht nicht in der Grafik, sondern in
`logic.ROOMS` und wird mit `logic.room_totals` berechnet. Dafür gibt es Tests.

**Das Zimmer wächst mit dem Level.** Jedes Deko-Teil in der SVG hat ein Attribut wie
`data-min-level="5"`. Python schickt das aktuelle Level mit `data`, und das JavaScript blendet
jedes Teil ein, dessen Mindestlevel erreicht ist:

```javascript
for (const el of root.querySelectorAll("[data-min-level]")) {
    el.style.display = data.level >= Number(el.dataset.minLevel) ? "" : "none";
}
```

Welche Teile es gibt, steht in `logic.ROOM_UPGRADES`. Daraus berechnen `room_upgrades`
(was ist da, was kommt als Nächstes) und `new_room_upgrades` (was ist beim Aufstieg neu,
für die Feier) die Texte. Ein Test prüft, dass jedes Level ab 2 genau ein Teil bringt.

**Für Java-Leute:** Das ist wie ein Event-Listener in Swing. Die Komponente feuert ein Event,
Python reagiert darauf. Nur dass „reagieren“ in Streamlit heißt: das Skript läuft neu und
fragt den Wert ab.

---

## 4. Datenbank: db.py

### Die Tabellen

```
assets             debts              goal                net_worth_history    settings
─────────          ─────────          ─────────           ─────────────────    ─────────
id  ◄──────┐       id                 id (immer 1)        day (Primärschlüssel) key
name       │       name               name                value                value (JSON)
category   │       category           target
value (≥ 0)│       amount (≥ 0)       monthly_rate
created_at │       created_at
           │
           │       savings
           │       ─────────
           │       id, day, note
           │       amount (≠ 0, + rein / − raus)
           └────── asset_id (optional: auf welches Konto gebucht)
```

| Tabelle | Inhalt | Besonderheit |
|---|---|---|
| `assets` | Vermögenswerte | `CHECK (value >= 0)`: negative Werte lehnt die Datenbank selbst ab |
| `debts` | Schulden | Betrag wird **positiv** gespeichert, abgezogen wird erst in `logic.net_worth` |
| `goal` | Das Sparziel | `CHECK (id = 1)`: Es kann technisch nur **ein** Ziel geben. `deadline` ist optional |
| `net_worth_history` | Ein Wert pro Tag | Daraus kommen „+250 € seit gestern“ und das Verlaufsdiagramm (`get_history`) |
| `savings` | Sparbuch: Ein- und Auszahlungen | `asset_id` verweist auf ein Konto; `get_savings` holt dessen Namen per `LEFT JOIN` |
| `wishes` | Wunschliste mit Bedenkzeit | `CHECK (status IN ('open', 'bought', 'skipped'))`; `decide_wish` ändert nur offene Wünsche, ein Doppelklick bucht also nicht zweimal |
| `subscriptions` | Abos | `CHECK (cycle IN ('monthly', 'yearly'))`; `cancel_subscription` hält die Kündigung fest und erhöht auf Wunsch die Sparrate, beides in einer Transaktion |
| `settings` | Kleinkram als Schlüssel/Wert | z. B. das Aussehen der Figur, die Annahmen der Zeitreise, ob das Onboarding erledigt ist, welche Abzeichen schon gefeiert wurden |

`init_db()` legt die Tabellen mit `CREATE TABLE IF NOT EXISTS` an. Das läuft bei jedem
Start und schadet nicht, wenn es sie schon gibt.

**Migration:** `CREATE TABLE IF NOT EXISTS` ändert eine Tabelle nicht, die es schon gibt.
Als das Zieldatum dazukam, hätte eine ältere `finanzen.db` die Spalte `deadline` also nie
bekommen. Deshalb schaut `init_db` nach (`PRAGMA table_info(goal)`) und ergänzt sie bei Bedarf:

```python
columns = [row["name"] for row in conn.execute("PRAGMA table_info(goal)")]
if "deadline" not in columns:
    conn.execute("ALTER TABLE goal ADD COLUMN deadline TEXT")
```

Ein Test baut extra eine „alte“ Datenbank und prüft, dass das Ziel danach noch da ist.
In größeren Projekten übernimmt so etwas ein Migrations-Werkzeug (z. B. Alembic in Python,
Flyway oder Liquibase in Java).

### Drei Techniken, die du erklären können solltest

**1. Platzhalter gegen SQL-Injection**

```python
conn.execute("INSERT INTO assets (name, category, value) VALUES (?, ?, ?)",
             (name, category, value))
```

Die `?` sind Platzhalter. SQLite setzt die Werte sicher ein. Würde man den Namen direkt in
den SQL-Text kleben, könnte ein Name wie `x'); DROP TABLE assets; --` die Datenbank zerstören.

**2. Context Manager für Verbindungen**

```python
with _connect(db_path) as conn:
    conn.execute(...)
```

`_connect` öffnet die Verbindung, speichert am Ende (`commit`) und schließt sie immer,
auch bei einem Fehler. Geht mitten drin etwas schief, wird nichts gespeichert. So bleibt
die Datenbank nie halb geändert.

**Bonus: Zwei Änderungen in einer Transaktion (Sparbuch)**

```python
with _connect(db_path) as conn:
    conn.execute("INSERT INTO savings (day, amount, note, asset_id) VALUES (?, ?, ?, ?)", ...)
    if asset_id is not None:
        conn.execute("UPDATE assets SET value = MAX(0, value + ?) WHERE id = ?", (amount, asset_id))
```

Bucht man eine Einzahlung auf das Tagesgeld, ändern sich zwei Tabellen. Beides steht im
selben `with`-Block, also in derselben Transaktion: Entweder klappt beides, oder es wird gar
nichts gespeichert. Ein Sparbuch-Eintrag ohne passende Kontobewegung kann es so nicht geben.
`delete_saving` macht es genauso rückwärts. Im Gespräch heißt das Stichwort **Atomarität**
(das A in ACID).

**3. Die Klasse `Database`: eine Datenbank-Datei pro Durchlauf**

```python
data = db.Database(demo.DEMO_DB_PATH if demo_mode else db.DB_PATH)
data.add_asset("ETF", "Depot", 500)   # landet garantiert in der richtigen Datei
```

`Database` hängt an jede Funktion aus `db.py` automatisch die richtige Datei an
(mit `__getattr__` und `functools.partial`). Die App spricht nur noch über dieses Objekt
mit der Datenbank. So kann kein Aufruf aus Versehen in der falschen Datei landen, auch nicht
in einem Dialog. Ein Test (`test_database_object_is_bound_to_one_file`) sichert das ab.

---

## 5. Rechenlogik: logic.py

### Reine Funktionen

`logic.py` enthält nur **reine Funktionen**: Werte rein, Ergebnis raus, keine Datenbank,
kein Streamlit, kein Zufall. Das macht sie leicht zu testen und zu verstehen.

### Die wichtigsten Funktionen

| Funktion | Was sie macht | Beispiel |
|---|---|---|
| `net_worth(assets, debts)` | Vermögen minus Schulden, kann negativ sein | 25.670 − 4.560 = 21.110 |
| `savings_total(assets, debts)` | Spargeld: Bankkonto, Depot und Krypto minus Schulden | 17.600 − 4.560 = 13.040 |
| `months_to_goal(current, target, rate)` | Monate bis zum Ziel, **aufgerundet** | 6.960 € fehlen, 400 €/Monat → 18 |
| `required_monthly_rate(...)` | Nötige Sparrate, auf den Cent aufgerundet | |
| `goal_progress(current, target)` | Fortschritt zwischen 0 und 1 | |
| `goal_milestones(...)` | 25/50/75 % mit Betrag und „erreicht?“ | |
| `months_saved(...)` | Wie viel früher man mit einer anderen Rate am Ziel ist | für den „Was wäre, wenn“-Regler |
| `get_level(value)` | Level 1 bis 7 und Fortschritt zum nächsten | 13.040 € Spargeld → Level 4 „Vermögens-Ninja“ |
| `get_badges(...)` | Die 8 Abzeichen und ob sie freigeschaltet sind | |
| `savings_by_month(savings)` | Sparbuch pro Monat: rein, raus, Saldo | +400 und −150 im Nov → Saldo 250 |
| `months_until(today, deadline)` | Monatsraten bis zum Zieldatum | 17.11.2026 → 1.7.2028: 20 |
| `goal_plan(...)` | Nötige Rate, „auf Kurs?“, Monate zu spät | 6.960 € in 15 Monaten → 464,00 €; mit 400 € 3 Monate zu spät |
| `average_monthly_saving(savings, today)` | Schnitt laut Sparbuch, letzte 3 abgeschlossene Monate | |
| `history_in_range(history, today, days)` | Tageswerte der letzten n Tage | 30 Tage mit heute → ab vor 29 Tagen |
| `history_summary(points)` | Veränderung, Rekord, Anzahl Tage; `None` unter 2 Punkten | |
| `saving_streak(savings, today)` | Monate in Folge im Plus | laufender Monat noch leer → zählt ab Vormonat |
| `simulate_future(...)` | Zeitreise: Stand für jeden Monat, mit Rendite auf das Depot | 400 €/Monat, 5 %, 10 Jahre → 80.697 € |
| `simulate_range(...)` | Glück und Pech: 2.000 zufällige Verläufe | 10 Jahre: 55.600 € / 80.700 € / 120.900 € |
| `redirect_to_savings(...)` | Was aus dem Geld für Abos werden könnte | 62,37 € im Monat, 10 Jahre → 9.628 € |
| `purchasing_power(amount, inflation, months)` | Was ein späterer Betrag nach heutigen Preisen wert ist | 80.697 € in 10 Jahren bei 2 % → rund 66.200 € |
| `cost_of_waiting(...)` | Was fehlt, wenn man später anfängt | 5 Jahre später, 10 Jahre Zeitraum → 34.620 € |
| `purchase_check(...)` | Was ein Kauf kostet: Spartage, Arbeitsstunden, Ziel, Level | 549 € bei 400 €/Monat → 42 Tage |
| `thought_through(wish)` | Wurde die Bedenkzeit eingehalten? | für das Abzeichen „Gut überlegt“ |
| `longest_streak(savings)` | Längste Serie aller Zeiten, schaltet Haustiere frei | 5 Monate in Folge → Hamster und Katze |
| `year_recap(...)` | Zahlen für den Jahresrückblick | |
| `saver_type(nets, thoughtful)` | Spartyp aus den Monatssalden, erste passende Regel gewinnt | Minus, dann 3 Monate Plus → „Comeback“ |
| `find_new_achievements(...)` | Was ist neu und muss gefeiert werden? | |
| `format_eur(value)` | Deutsches Zahlenformat | 1234.5 → „1.234,50 €“ |

### Durchdachte Randfälle (gut fürs Gespräch)

- **Aufrunden bei Monaten:** Fehlen 3,2 Monatsraten, ist man erst im **4.** Monat am Ziel.
  Deshalb `math.ceil`.
- **Sparrate 0:** `months_to_goal` gibt `None` zurück („nie erreichbar“), statt durch
  null zu teilen und abzustürzen.
- **Ziel schon erreicht:** gibt `0` zurück.
- **Prozent-Veränderung bei 0 oder negativem Startwert:** wird weggelassen, weil
  „+∞ %“ oder ein Vorzeichenwechsel irreführend wäre.
- **Feiern nur einmal:** `find_new_achievements` vergleicht mit dem, was schon gefeiert
  wurde. Fällt man durch neue Schulden ein Level zurück und steigt wieder auf, gibt es
  keine zweite Feier. Nach einem Update wird nicht alles Alte auf einmal gefeiert.

### Die Zeitreise: Rechnen mit Zinseszins

`simulate_future` geht Monat für Monat vor: Erst wächst das Depot, dann kommt die Sparrate dazu.
Drei Entscheidungen darin kannst du im Gespräch erklären:

- **Monatsrendite über die 12. Wurzel:** 5 % im Jahr sind nicht 5 ÷ 12 % im Monat. Durch den
  Zinseszins kämen sonst 5,12 % heraus. `(1 + 0.05) ** (1 / 12)` ergibt nach 12 Monaten genau 5 %.
- **Lieber zu vorsichtig:** Nur das Depot bekommt eine Rendite. Für Krypto kann niemand seriös eine
  annehmen. Die App nennt das Ergebnis immer Rechenbeispiel und zeigt auch die heutige Kaufkraft,
  weil 660.000 € in 40 Jahren viel weniger wert sind, als sie klingen.
- **Gegenproben in den Tests:** Mit 0 % Rendite muss die Zeitreise auf denselben Monat kommen wie
  `months_to_goal`. Und die Schleife muss dasselbe ergeben wie die geschlossene Formel für
  regelmäßige Raten.

**Schnelle Regler:** Die Zeitreise läuft in einer Funktion mit `@st.fragment`. Schiebt man den Regler,
startet Streamlit nur diese Funktion neu statt des ganzen Skripts.

### Glück und Pech: eine Monte-Carlo-Simulation

Eine einzelne Linie wirkt genauer, als sie ist. `simulate_range` spielt die Zukunft deshalb 2.000-mal
durch. In jedem Verlauf bekommt jeder Monat eine zufällige Rendite. Danach sortiert die Funktion die
Ergebnisse und liest drei Werte ab: 10 % der Verläufe liegen unter „Pech“, die Hälfte unter „Mitte“,
10 % über „Glück“.

- **Fester Startwert für den Zufall (`seed=1`):** Sonst sprängen die Zahlen bei jedem Klick, und Tests
  wären nicht möglich. Es ist immer dieselbe Stichprobe.
- **Gegenproben in den Tests:** Ohne Schwankung muss jeden Monat dasselbe herauskommen wie in
  `simulate_future`. Mit Schwankung wird das Ergebnis mit der Formel der Log-Normalverteilung verglichen.
- **Tempo:** `numpy` rechnet alle 2.000 Verläufe auf einmal, 40 Jahre dauern rund 0,2 Sekunden.
  `st.cache_data` merkt sich das Ergebnis, der Jahres-Regler liest nur noch ab.
- **Grenze:** 15 % Schwankung ist eine grobe Annahme, und das Modell kennt keine Crashs, die häufiger sind
  als bei einer Normalverteilung. Das steht auch in der App.

### Datensicherung: warum erst prüfen, dann speichern

Eine Datei von außen kann kaputt oder verändert sein. `backup.parse` prüft deshalb alles, bevor
etwas gespeichert wird, zuletzt mit einer Generalprobe in einer Datenbank im Arbeitsspeicher. Dort
greifen dieselben `CHECK`-Regeln wie in der echten. Spaltennamen kann man in SQL nicht als `?` übergeben,
deshalb müssen sie genau zum Aufbau der Tabellen passen, sonst wäre das eine Lücke für SQL-Injection.

### Wünsche: warum die App das Nachdenken belohnt

Das Abzeichen „Gut überlegt“ gibt es, sobald man 30 Tage gewartet hat, egal wie man sich entscheidet.
Würde die App nur den Verzicht belohnen, könnte man Abzeichen sammeln, indem man sich Dinge
„wünscht“, die man nie kaufen wollte. „Nicht ausgegeben“ bringt aus demselben Grund keine XP.

### Figur, Haustiere und Rückblick: drei Entscheidungen zum Erklären

- **Eine Zeichnung, drei Orte:** Die Figur steht im Zimmer, in der Vorschau und auf der Karte.
  Gezeichnet ist sie nur einmal (`character.FIGURE`). Jedes Teil trägt eine Markierung wie
  `data-part="hair:lang"`, und je nach Auswahl bleiben nur die passenden Teile sichtbar.
- **Belohnen ohne Strafe:** Für Haustiere zählt die längste Serie aller Zeiten. Viele Apps nehmen
  einem nach einem schlechten Monat alles weg. Das frustriert gerade die, die Hilfe brauchen.
- **Privat als Standard:** Die Karte ist zum Teilen da, also zeigt sie erst einmal keine Beträge
  (*Privacy by Default*). Auch Level und Krone fehlen, denn Level 4 heißt „hat mindestens 10.000 €“.
  Ein Test vergleicht zwei Karten mit 0 € und 500.000 € Spargeld: Sie müssen identisch sein.

**Ein echter Fehler aus dem Browser-Test:** „Fertig“ schloss den Rückblick nicht, sondern sprang auf
Seite 1. Grund: Eine `on_click`-Funktion läuft in Streamlit *vor* dem Skript. Sie setzte die Seite
zurück, und damit gab es den „Fertig“-Zweig mit `st.rerun()` nicht mehr. Der Test dazu schlug mit dem
alten Code fehl und läuft mit dem neuen durch.

### Level-System

**Warum das Level am Spargeld hängt:** Anfangs zählte das ganze Nettovermögen. Dann hätte ein
Sneaker-Eintrag für 5.000 € das Level erhöht, und die App hätte Leute zum Geldausgeben motiviert.
Jetzt zählen nur Bankkonto, Depot und Krypto minus Schulden. Kaufst du Sneaker vom Konto, bleibt
das Nettovermögen gleich, aber dein Spargeld sinkt. Der Test
`test_buying_sneakers_never_gives_a_reward` sichert das ab. Auch die Abzeichen passen dazu:
„Notgroschen“ (1.000 € auf dem Bankkonto) und „Monatsziel“ (Sparrate in einem Monat geschafft).

| Level | ab Spargeld | Name |
|---|---|---|
| 1 | 0 € | 🐣 Sparschwein-Rookie |
| 2 | 1.000 € | 🪙 Münzsammler |
| 3 | 5.000 € | 💼 Budget-Boss |
| 4 | 10.000 € | 🥷 Vermögens-Ninja |
| 5 | 25.000 € | 🦸 Investment-Held |
| 6 | 50.000 € | 👑 Finanz-Legende |
| 7 | 100.000 € | 🚀 Six-Figure-Champion |

---

## 6. Der KI-Assistent: assistant.py

Das ist der Teil, über den du im Gespräch am meisten erzählen kannst.

### Das Problem: KI und Zahlen

Sprachmodelle sind gut im Formulieren, aber beim Rechnen nicht verlässlich. Sie können
eine plausibel klingende, aber falsche Zahl nennen („Halluzination“). In einer Finanz-App
ist das gefährlich: Zeigt der Chat 17 Monate und das Dashboard 18, vertraut niemand mehr der App.

### Die Lösung: Tool Use (Funktionsaufrufe)

**Die KI rechnet nie selbst.** Sie bekommt zwei Werkzeuge (Tools), die auf `logic.py`
zurückgreifen, und entscheidet nur, *wann* sie welches aufruft:

| Tool | Frage dahinter |
|---|---|
| `berechne_monate_bis_betrag` | „Wie lange brauche ich noch bis 50.000 €?“ |
| `berechne_noetige_sparrate` | „Wie viel muss ich sparen, um das Ziel in 12 Monaten zu schaffen?“ |

### Der Ablauf einer Frage

```
Nutzer: „Wie lange brauche ich bis 50.000 €?“
   │
   ▼
app.py ──► assistant.ask()
              │  1. build_context(): aktuelle Zahlen als JSON, alle aus logic.py
              │  2. Nachricht = <finanzdaten>{…}</finanzdaten> + Frage
              ▼
         Claude API
              │  Antwort: „Ich möchte berechne_monate_bis_betrag aufrufen,
              │            mit zielbetrag_eur=50000, monatliche_sparrate_eur=400“
              ▼
         run_tool(): rechnet mit logic.months_to_goal  →  {"monate": 93, …}
              │
              ▼  Ergebnis zurück an Claude
         Claude API
              │  Antwort: „Mit deiner Sparrate von 400 € brauchst du noch 93 Monate …“
              ▼
app.py zeigt die Antwort + aufklappbar „So hat die App gerechnet“
```

Diese Schleife läuft höchstens `MAX_TOOL_ROUNDS = 5` Mal. Das ist eine Sicherheitsgrenze,
damit eine Frage nie endlos Rechenaufrufe (und Kosten) erzeugt.

### Der Systemprompt: Regeln für die KI

`SYSTEM_PROMPT` legt fest, wie sich der Assistent verhält. Die vier Abschnitte:

1. **Daten:** Was im `<finanzdaten>`-Block steht und dass immer der neueste gilt.
2. **Zahlen:** Jede Zahl muss aus den Daten oder einem Tool stammen. Kann die App etwas
   nicht berechnen (z. B. Steuern oder Kreditzinsen), sagt der Assistent das ehrlich, statt zu raten.
3. **Keine Anlageberatung:** Er erklärt Begriffe (ETF, Diversifikation), empfiehlt aber
   keine konkreten Käufe, Verkäufe oder Aufteilungen und verweist auf unabhängige Beratung.
   Anlageberatung ist in Deutschland reguliert und erlaubnispflichtig. Eine App ohne
   Zulassung darf sie nicht anbieten.
4. **Stil:** Deutsch, du-Form, kurz, motivierend.

### Weitere Details, die zeigen, dass du mitgedacht hast

- **`"strict": True`** bei den Tools: Die API garantiert, dass Claude die Felder mit dem
  richtigen Typ schickt. Zusätzlich prüft `run_tool` die Eingaben selbst (z. B. Betrag > 0),
  denn Eingaben von außen prüft man immer.
- **Verlauf nur bei Erfolg übernehmen:** `ask()` arbeitet auf einer Kopie des
  Gesprächsverlaufs und übernimmt sie erst am Ende. Bricht die Verbindung ab, bleibt kein
  halbes Gespräch zurück.
- **Verständliche Fehler:** `friendly_error()` übersetzt technische Fehler (falscher Key,
  zu viele Anfragen, offline) in Sätze für Nutzer.
- **Modellwahl:** `claude-sonnet-5-5` statt des größten Modells, weil es für diese Aufgabe
  reicht und etwa die Hälfte kostet. Eine typische Kosten-Nutzen-Abwägung.
- **Ohne API-Key** ist der Chat deaktiviert und zeigt eine Anleitung, statt abzustürzen.

### Zwei Wege zu Claude: API-Key oder eigenes Abo

Normalerweise spricht die App über einen **API-Key** mit Claude, bezahlt wird pro Frage. Mit
`ASSISTENT_ZUGANG=abo` in der `.env` läuft der Chat stattdessen über dein **eigenes Claude-Abo**.
Dafür startet `abo.py` mit dem *Claude Agent SDK* im Hintergrund Claude Code, wo du angemeldet bist.

- Das SDK könnte auch Dateien lesen und Befehle ausführen. Das ist abgeschaltet (`tools=[]`),
  Claude bekommt nur die beiden Rechen-Tools.
- Datenkontext, Systemprompt und Rechnungen sind dieselben wie beim API-Weg.
- **Nur für dich privat:** Anthropic erlaubt Entwicklern nicht, ihren Nutzern einen
  claude.ai-Login anzubieten. Für ein Produkt braucht es den API-Key.

---

## 7. Design und Bedienbarkeit

### Designsystem mit Tokens

Alle Farben, Abstände, Schriftgrößen und Radien stehen an **einer** Stelle: `theme.py`.
Von dort gehen sie an drei Ziele:

| Ziel | Wie |
|---|---|
| Eigene HTML-Bausteine | `theme.css_variables()` erzeugt CSS-Variablen wie `--color-primary`; `styles/app.css` benutzt nur diese |
| Streamlits Bausteine (Buttons, Tabs) | `.streamlit/config.toml` mit denselben Werten |
| Diagramme | Plotly liest die Python-Werte direkt |

Ein Test stellt sicher, dass `app.css` **keine** festen Farben enthält. Will man das
Aussehen ändern, ändert man eine Zeile in `theme.py`, und alles zieht mit.

### Hell und Dunkel

Es gibt zwei Paletten mit denselben Namen. Umgeschaltet wird im Menü ⋮ oben rechts.
Ein kleiner unsichtbarer Baustein (`theme_sync` in `app.py`, JavaScript über Streamlits
offizielle Komponenten-API) merkt den Wechsel und meldet ihn an Python, weil Streamlit
dabei selbst nicht neu startet.

### Barrierefreiheit: Kontrast nach WCAG

WCAG sind die internationalen Richtlinien für barrierefreie Webinhalte. `tests/test_theme.py`
berechnet das Kontrastverhältnis wie die Richtlinie und prüft es in beiden Varianten:

- Haupttext mindestens **7 : 1**
- Nebentext mindestens **4,5 : 1**
- weiße Schrift auf farbigen Flächen (Kopfbereich, Chat-Blasen) mindestens **4,5 : 1**

### Handy-Ansicht

Bei 390 px Breite geprüft. Die Tabs brechen auf mehrere Zeilen um, Listeneinträge stellen den
Betrag unter den Namen, und das Diagramm kommt ohne Legende aus, weil die Kacheln darunter
dieselbe Information zeigen.

### Design-Review

In [design-review.md](design-review.md) steht ein kritischer Blick auf die eigene App: was
inkonsistent oder überladen war, nach Wichtigkeit geordnet, und welche fünf Punkte behoben
wurden. Dass man die eigene Arbeit kritisch prüft, ist im Gespräch ein starkes Signal.

---

## 8. Tests

### Was getestet wird

| Datei | Prüft |
|---|---|
| `test_logic.py` | Alle Rechnungen inkl. Randfälle (Sparrate 0, Ziel erreicht, negatives Nettovermögen) |
| `test_db.py` | Speichern, Lesen, Ändern, Löschen in einer frischen Test-Datenbank; Ablehnen negativer Beträge |
| `test_assistant.py` | Datenkontext, Tools, Fehlerfälle und die Tool-Schleife mit einem **simulierten** Claude |
| `test_abo.py` | Zugang über das Claude-Abo mit einem **simulierten** Agent SDK |
| `test_character.py` | Jede Frisur mit jedem Extra, Haustiere nur bei passender Serie, die Karte verrät keine Beträge |
| `test_app.py` | Die Oberfläche ohne Browser: Streamlits `AppTest` führt `app.py` aus, die Tests klicken und tippen per Python |
| `test_backup.py` | Sicherung kommt vollständig zurück; beschädigte Dateien werden abgelehnt, ohne etwas zu ändern |
| `test_theme.py` | `config.toml` passt zu `theme.py`, keine festen Farben im CSS, Kontrast nach WCAG |
| `test_demo.py` | Beispieldaten sind vollständig und berühren nie die echte Datenbank |

### Zwei Techniken, die du kennen solltest

**Isolierte Test-Datenbank:** Jeder Datenbank-Test bekommt eine frische Datei in einem
temporären Ordner (`tmp_path` von pytest). Die Tests berühren nie deine echten Daten und
beeinflussen sich nicht gegenseitig.

**Simulierte KI (Mock):** Die Tests für den Assistenten rufen nicht die echte API auf. Sie
geben `ask()` einen nachgebauten Client, der vorgegebene Antworten liefert. So laufen die
Tests ohne Internet, ohne Kosten und immer gleich. Dass das geht, liegt daran, dass `ask()`
den Client als Parameter annimmt (`client=None`). Das nennt man *Dependency Injection*.

**Test mit echten Antworten:** Über den Claude-Login (`abo.py`) hat der Assistent am 24.12.2026 drei
Fragen zu den Beispieldaten beantwortet, darunter eine Rückfrage. Alle Zahlen stimmten mit der App
überein (z. B. 93 Monate bis 50.000 €). Später kamen zwei Fragen zu Zeitreise und Kauf-Check dazu, ebenfalls mit richtigen Zahlen.
Der Weg über den API-Key ist noch nicht mit der echten API getestet.

---

## 9. Sicherheit und Datenschutz

| Risiko | Schutz in der App |
|---|---|
| API-Key landet im Code oder auf GitHub | Key steht nur in `.env`; `.env` steht in `.gitignore`. Im Repo liegt nur die leere Vorlage `.env.example` |
| Persönliche Finanzdaten landen im Repo | `*.db` und die Sicherungsdateien (`levelup-sicherung-*.json`) stehen in `.gitignore` |
| SQL-Injection | Platzhalter `?` in allen SQL-Befehlen |
| Eingeschleustes HTML/JavaScript (XSS) | Nutzereingaben laufen durch `html.escape()`, bevor sie in HTML landen |
| Ungültige Werte (negativ, leer) | Prüfung im Formular **und** `CHECK`-Regeln in der Datenbank |
| Demo überschreibt echte Daten | Eigene Datei `demo.db`, `Database`-Objekt, Test dafür |
| Festplatte kaputt, Daten weg | Sicherung als Datei speichern und wieder einspielen |
| Beschädigte oder manipulierte Sicherung | Vollständige Prüfung vor dem Speichern, eine Transaktion, alter Stand bleibt als Datei |
| KI gibt Anlageberatung | Verbot im Systemprompt, Hinweis „Keine Anlageberatung“ im Chat |
| Daten gehen an einen Dienstleister | Der Chat sagt offen: „Deine erfassten Daten werden dafür an Claude (Anthropic) gesendet.“ Ohne eine Frage im Chat wird nichts gesendet |
| Andere im selben WLAN öffnen die App | `address = "localhost"` in `.streamlit/config.toml`: nur auf deinem Rechner erreichbar |

**Datenschutz-Gedanke (DSGVO):** Die Daten bleiben lokal auf dem Rechner. Nur wenn man
den Assistenten benutzt, gehen die erfassten Zahlen an die API. Das steht transparent im
Chat. In einem echten Produkt müsste man das in der Datenschutzerklärung regeln und die
Daten möglichst sparsam schicken (Datenminimierung).

---

## 10. Git und Arbeitsweise

- Jeder Entwicklungsschritt ist ein eigener **Commit** mit verständlicher Nachricht
  (`git log --oneline` zeigt die Geschichte).
- Das **README** wurde bei jedem Schritt mitgepflegt.
- Gearbeitet wurde in kleinen Schritten: umsetzen → im Browser prüfen → Tests → committen.
- Entstanden ist das Projekt **mit KI-Unterstützung** (Claude Code). Sag das offen. Wichtig
  ist, dass du jede Entscheidung erklären kannst, und dafür ist diese Anleitung da.

Nützliche Befehle:

```bash
git log --oneline
```

```bash
git show --stat HEAD
```

```bash
git diff
```

---

## 11. Grenzen und Ausbau

Die Grenzen der eigenen Lösung zu kennen, wirkt professioneller als so zu tun, als gäbe es
keine. Das hier ist ein **Prototyp für eine Person auf einem Rechner**.

| Grenze heute | Wie man es ausbauen würde |
|---|---|
| Nur ein Nutzer, keine Anmeldung | Benutzerkonten mit Login, Daten pro Nutzer getrennt |
| SQLite-Datei lokal | Server-Datenbank (z. B. PostgreSQL) in der Cloud (Azure, AWS, Google Cloud) |
| Daten und Sicherungen sind unverschlüsselt | Verschlüsselung mit einem Passwort |
| Werte werden von Hand eingetragen | Anbindung an Banken über offene Schnittstellen (PSD2) oder Kurs-APIs für ETFs und Krypto |
| Sammlerstücke sind Schätzwerte | Preisdaten aus Marktplätzen, Hinweis auf Unsicherheit |
| Zeitreise ohne Steuern, Gebühren und Kreditraten; Schwankung ist eine feste Annahme | Kosten einrechnen, Schwankung aus echten Kursdaten schätzen |
| Streamlit ist für Prototypen gemacht | Für ein großes Produkt: eigenes Frontend (z. B. React) mit Python-Backend; `logic.py` und `db.py` bleiben |
| KI-Kosten unbegrenzt | Limits pro Nutzer, Kosten-Monitoring, Caching |
| Kein Monitoring | Logging, Fehlerberichte, Nutzungsstatistik (datenschutzkonform) |

---

## 12. Der Bezug zu Deloitte

Deloitte berät Unternehmen in Bereichen wie Technologie, Daten und KI, Risiko und
Regulierung, Finanzen und Prüfung. Je nach Stelle betonst du andere Teile des Projekts.
**Passe die Schwerpunkte an die Stellenbeschreibung an.**

| Wenn die Stelle eher … ist | dann betone |
|---|---|
| Technologie-/Softwareberatung | Architektur (Teil 2), Tests (Teil 8), Ausbau in die Cloud (Teil 11) |
| Daten und KI | Tool Use und Schutz vor Halluzinationen (Teil 6), Modellwahl nach Kosten-Nutzen |
| Risiko, Regulierung, Cyber | Sicherheit und Datenschutz (Teil 9), keine Anlageberatung, Transparenz bei KI |
| Financial Services | Fachlogik (Nettovermögen, Sparrate, Zielmonat), Zielgruppe junge Anleger |
| Design/Customer Experience | Designsystem, WCAG-Kontrast, Handy-Ansicht, Design-Review (Teil 7) |

### Drei Gedanken, die nach Beratung klingen

1. **Vertrauenswürdige KI:** Die KI bekommt klare Grenzen (rechnet nicht selbst, keine
   Anlageberatung, sagt offen, was sie nicht kann), und man sieht, welche Rechnung gelaufen
   ist. Das sind genau die Fragen, die Unternehmen beim Einsatz von KI beschäftigen:
   Nachvollziehbarkeit, Verlässlichkeit, Regulierung. Deloitte hat dafür ein eigenes
   Rahmenwerk („Trustworthy AI“). Schau es dir vor dem Gespräch kurz an.
2. **Nutzen für die Zielgruppe:** Junge Leute haben oft kein Gefühl dafür, was sie besitzen,
   und zählen Dinge wie Sneaker oder Sammelkarten gar nicht mit. Die App macht das sichtbar,
   und die Gamification hält sie bei der Stange.
3. **Vom Prototyp zum Produkt:** Du weißt, was fehlt (Teil 11), und kannst einen Weg
   dorthin skizzieren. Das ist typische Beraterarbeit.

---

## 13. Fragen aus dem Gespräch, mit Antwortskizzen

Antworte in eigenen Worten. Die Skizzen zeigen nur, was hineingehört.

**1. „Erzählen Sie mir von Ihrem Projekt.“**
→ Der 30-Sekunden-Pitch aus Teil 1. Dann warten, wo nachgefragt wird.

**2. „Warum Streamlit und nicht z. B. React?“**
→ Ziel war ein funktionierender Prototyp in Python. Streamlit macht eine Web-App ohne
eigenes Frontend möglich. Grenze: Das Design ist eingeschränkt, daher eigenes CSS. Für ein
großes Produkt würde ich das Frontend austauschen; dank der Trennung in Schichten blieben
Logik, Datenbank und KI gleich.

**3. „Wie verhindern Sie, dass die KI falsche Zahlen nennt?“**
→ Tool Use: Die KI rechnet nicht, sondern ruft meine getesteten Funktionen auf. Der
Systemprompt verbietet eigene Rechnungen. Alle Zahlen kommen aus derselben Quelle wie die
Anzeige. Und der Nutzer sieht, welche Rechnung gelaufen ist.

**4. „Was passiert, wenn die KI-API nicht erreichbar ist?“**
→ Der Fehler wird abgefangen und als verständlicher Satz angezeigt („Keine Verbindung …“).
Der Gesprächsverlauf bleibt sauber, weil er nur bei Erfolg übernommen wird. Der Rest der
App funktioniert ohne KI ganz normal.

**5. „Wie haben Sie die Qualität sichergestellt?“**
→ Rund 100 automatische Tests mit pytest, darunter Randfälle und eine simulierte KI. Nach
jedem Schritt Prüfung im Browser, auch auf Handybreite und in beiden Farbvarianten. Und ein
eigenes Design-Review.

**6. „Was war der schwierigste Fehler?“**
→ Im Demo-Modus hat das Löschen in einem Dialog die echte Datenbank getroffen. Ursache:
Streamlit führt bei Klicks in einem Dialog nur die Dialog-Funktion neu aus, und die alte
Lösung, sich die Datei global zu merken, griff dort nicht. Lösung: ein `Database`-Objekt,
das fest an eine Datei gebunden ist, plus ein Test, der das absichert. Lehre: Annahmen über
ein Framework überprüfen, und wo Daten verloren gehen können, mit Tests absichern.

**7. „Wie sicher ist die App?“**
→ Teil 9 durchgehen: Key in `.env` und nicht im Repo, SQL-Platzhalter, `html.escape`,
Prüfungen in Formular und Datenbank. Ehrlich ergänzen: Es gibt keine Anmeldung und keine
Verschlüsselung, weil es ein lokaler Prototyp ist.

**8. „Darf eine App überhaupt Finanztipps geben?“**
→ Anlageberatung ist reguliert und erlaubnispflichtig. Deshalb erklärt der Assistent nur
Begriffe und die eigenen Zahlen, empfiehlt aber nichts und verweist auf unabhängige
Beratung wie die Verbraucherzentrale.

**9. „Was würden Sie als Nächstes bauen?“**
→ Aus Teil 11 zwei Punkte wählen, z. B. Benutzerkonten mit Cloud-Datenbank und eine
Anbindung an Kurs-APIs, damit ETF- und Krypto-Werte automatisch aktuell sind.

**10. „Wie haben Sie KI beim Programmieren eingesetzt?“**
→ Offen sagen: mit einem KI-Programmierassistenten, Schritt für Schritt. Ich habe die
Anforderungen formuliert, jeden Schritt in der App geprüft, Fehler gefunden und die
Entscheidungen verstanden. Das ist die Arbeitsweise, die in vielen Teams gerade entsteht.

**11. „Was bedeutet Nettovermögen in Ihrer App, und warum kann es negativ sein?“**
→ Vermögen minus Schulden. Hat jemand 2.000 € auf dem Konto und 5.000 € Autokredit, ist
es −3.000 €. Die App zeigt das ehrlich an; der Level-Balken bleibt dann leer statt negativ.

**12. „Warum Gamification?“**
→ Sparen ist für viele junge Leute abstrakt und langweilig. Level, Abzeichen und
Meilensteine geben kleine Erfolgserlebnisse auf dem Weg. Gefeiert wird jeder Erfolg nur
einmal, damit es nicht nervt. Belohnt wird nur Spargeld, nicht Besitz: Sonst würde die App zum
Kaufen motivieren. Diesen Fehler hatte die erste Version, und ich habe ihn selbst gefunden.

---

## 14. Glossar

| Begriff | Bedeutung |
|---|---|
| **API** | Schnittstelle, über die ein Programm die Dienste eines anderen nutzt, hier die KI von Anthropic |
| **API-Key** | Geheimer Schlüssel, der zeigt, wer die API benutzt (und wer zahlt) |
| **Commit** | Ein gespeicherter Stand in Git mit Beschreibung |
| **Context Manager** | Python-Konstrukt `with …:`, das Aufräumen (z. B. Verbindung schließen) garantiert |
| **CSS-Variable / Token** | Benannter Gestaltungswert wie `--color-primary`, an einer Stelle definiert |
| **Dependency Injection** | Eine Funktion bekommt ihre Abhängigkeit (z. B. den KI-Client) übergeben, statt sie selbst zu erzeugen. Macht Tests mit Attrappen möglich |
| **Halluzination** | Eine KI erfindet etwas, das plausibel klingt, aber falsch ist |
| **Mock** | Nachgebaute Attrappe für Tests, z. B. eine simulierte KI |
| **Monte-Carlo-Simulation** | Etwas sehr oft mit Zufallszahlen durchspielen, um zu sehen, wie weit die Ergebnisse streuen |
| **Nettovermögen** | Vermögen minus Schulden |
| **Reine Funktion** | Gibt bei gleicher Eingabe immer dasselbe zurück und ändert nichts außerhalb |
| **Rerun** | Streamlits Neustart des Skripts nach einer Interaktion |
| **Separation of Concerns** | Trennung der Zuständigkeiten: jede Datei eine Aufgabe |
| **session_state** | Streamlits Speicher, der die Reruns überlebt |
| **SQL-Injection** | Angriff, bei dem Eingaben als Datenbank-Befehl ausgeführt werden |
| **Systemprompt** | Grundregeln, die eine KI vor jedem Gespräch bekommt |
| **Tool Use** | Die KI ruft vorher definierte Funktionen des Programms auf |
| **WCAG** | Richtlinien für barrierefreie Webinhalte, u. a. Mindestkontraste |
| **XSS** | Cross-Site-Scripting: eingeschleuster Code in einer Webseite |

---

## 15. Übungen

Mach jede Übung, schau dir die Wirkung in der App an und mach sie danach mit
`git checkout -- <datei>` wieder rückgängig (oder behalte sie, wenn sie dir gefällt).

**Vorher prüfen:** `git status` muss „nothing to commit“ zeigen. `git checkout -- <datei>`
verwirft **alle** nicht committeten Änderungen an der Datei, nicht nur deine Übung.

1. **Level ändern:** Setz in `logic.py` bei `LEVELS` die Grenze für Level 2 von 1.000 auf
   500 €. Starte die App. Was ändert sich? Lass dann `python -m pytest` laufen. Welcher Test
   schlägt fehl und warum? *(Lernziel: Tests schützen vor ungewollten Änderungen.)*
2. **Neue Kategorie:** Füg in `logic.py` bei `CATEGORIES` „Uhren“ mit ⌚ hinzu. Starte die
   Tests. Welcher schlägt fehl? Was musst du in `theme.py` ergänzen? *(Lernziel: Wie Daten,
   Design und Tests zusammenhängen.)*
3. **Farbe ändern:** Ändere in `theme.py` die Farbe `primary`. Was passiert in der App, was
   in den Tests? *(Lernziel: Designsystem.)*
4. **Neues Abzeichen:** Füg in `get_badges` ein Abzeichen „Schuldenfrei“ hinzu, das man
   bekommt, wenn es Vermögen, aber keine Schulden gibt. Schreib dazu einen Test in
   `test_logic.py`. *(Lernziel: Funktion + Test selbst schreiben.)*
5. **SQL ansehen:** Öffne `finanzen.db` mit einem Werkzeug wie „DB Browser for SQLite“ und
   schau dir die Tabellen an. Finde die Zeile mit deinem Sparziel. *(Lernziel: Datenbank.)*
6. **Den Systemprompt lesen:** Lies `SYSTEM_PROMPT` in `assistant.py` und überleg, welche
   Frage ein Nutzer stellen könnte, die die Regeln austestet. Wie sollte der Assistent
   antworten? *(Lernziel: KI-Verhalten steuern.)*
7. **Erklär es jemandem:** Erklär einer Person ohne Programmierkenntnisse in drei Minuten,
   wie der Assistent eine Frage beantwortet. Wenn das klappt, bist du bereit fürs Gespräch.
