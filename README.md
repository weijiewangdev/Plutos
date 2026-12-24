# 🚀 LevelUp Finanzen

Eine gamifizierte Finanz-App für junge Anleger, gebaut mit Python und Streamlit.
Du erfasst dein Vermögen, siehst, wie es sich auf Kategorien verteilt, setzt dir ein
Sparziel und steigst dabei Level auf und sammelst Abzeichen. Belohnt wird nur echtes Sparen:
Neue Sneaker machen dein Zimmer voller, bringen aber kein höheres Level.

## Screenshots

Aufgenommen mit den Beispieldaten aus dem Demo-Modus.

![Pixel-Zimmer: Kleiderschrank, Sammlerregal, Trading-PC, Schatztruhe und Garage mit Beträgen](docs/screenshots/zimmer.jpg)

*Dein Zimmer: Jedes Möbelstück steht für einen Teil deines Vermögens. Ein Klick zeigt, was drin ist.
Die Figur gestaltest du selbst, die Katze hat sie sich mit 3 Monaten in Folge erspart.*

![Jahresrückblick: Karte zum Teilen mit Figur, Monatsbalken und Spartyp, ohne Beträge](docs/screenshots/rueckblick.jpg)

*Der Jahresrückblick endet mit einer Karte zum Teilen. Beträge stehen nur drauf, wenn du willst.*

![Zeitreise: das Zimmer im Jahr 2066, die Figur mit Brille, grauen Schläfen und Krone](docs/screenshots/zukunft.jpg)

*Die Zeitreise: So könnten dein Spargeld, dein Zimmer und du selbst in 40 Jahren aussehen (Rechenbeispiel).*

| Startseite | Level und Abzeichen |
|---|---|
| ![Dashboard mit Nettovermögen und Kennzahl-Karten](docs/screenshots/dashboard.jpg) | ![Level-Stufen und Abzeichen-Galerie](docs/screenshots/gamification.jpg) |
| **Vermögen** | **Sparziel** |
| ![Donut-Diagramm und Kategorie-Kacheln](docs/screenshots/vermoegen.jpg) | ![Fortschrittsring mit Meilensteinen](docs/screenshots/sparziel.jpg) |

<img src="docs/screenshots/handy-hell.jpg" alt="Startseite auf dem Handy in der hellen Variante" width="260">

*Handy-Ansicht (390 px) in der hellen Variante*

## Funktionen (Etappe 1)

- **Vermögen erfassen:** Name, Kategorie und aktueller Wert. Kategorien: Bankkonto, Depot,
  Krypto, Sammelkarten, Sneaker, Kleidung, Collectibles, Auto
- **Nettovermögen** gesamt und pro Kategorie, mit Donut-Diagramm
- **Vermögensliste als Karten:** pro Eintrag Kategorie-Icon, Name, Kategorie-Etikett, Wert und
  Anteil, dazu ✏️ **Bearbeiten** (Fenster mit vorausgefülltem Formular) und 🗑️ **Löschen**
  (mit Rückfrage, damit nichts aus Versehen verschwindet)
- **Sparziel:** Zielbetrag und monatliche Sparrate eingeben. Die App berechnet, wie viele
  Monate es noch dauert und in welchem Monat du das Ziel erreichst:
  - großer **Fortschrittsring** (SVG) mit Punkten für die **Meilensteine 25, 50 und 75 %**;
    daneben die Meilensteine als Liste, der nächste offene ist hervorgehoben
  - ein Satz wie „Bei deiner Sparrate von 250,00 € erreichst du dein Ziel im Mai 2029.“
  - **„Was wäre, wenn …“-Regler:** Sparrate verschieben und sofort sehen, wie viele Monate
    du früher (oder später) am Ziel bist; mit einem Klick als neue Sparrate übernehmen
  - **Zieldatum (optional):** „Ich will das bis Juli 2028.“ Die App rechnet aus, wie viel du
    dafür pro Monat brauchst, ob deine Sparrate reicht und wie viele Monate du sonst zu spät
    bist. Die nötige Rate lässt sich mit einem Klick übernehmen. Darunter steht, was laut
    Sparbuch in den letzten drei abgeschlossenen Monaten im Schnitt übrig blieb. Auch die
    Sparziel-Karte auf der Übersicht zeigt „auf Kurs ✓“ oder die nötige Rate

    ![Zieldatum mit nötiger Sparrate, Warnung und Button zum Übernehmen](docs/screenshots/zieldatum.jpg)
- **Gamification:** 7 Level (vom Sparschwein-Rookie bis zum Six-Figure-Champion) und 8 Abzeichen
- **Lokale Speicherung** in einer SQLite-Datei (`finanzen.db`)

## Erster Start: Onboarding und leere Zustände

Wer die App zum ersten Mal öffnet (noch keine Daten), sieht ein kurzes **Onboarding** in drei
Schritten mit Fortschrittsanzeige:

1. **Willkommen:** was die App kann, Hinweis, dass die Daten lokal bleiben
2. **Erster Vermögenswert:** dasselbe Formular wie im Tab Vermögen
3. **Sparziel:** Name, Zielbetrag, Sparrate, auf Wunsch ein Zieldatum

Jeder Schritt lässt sich überspringen. Danach merkt sich die App in der Tabelle `settings`
(`onboarding_done`), dass es erledigt ist. Was im Onboarding freigeschaltet wurde
(z. B. „Erster Schritt“), wird anschließend auf dem Dashboard gefeiert.

Statt leerer Tabellen oder Diagramme zeigt die App **freundliche Platzhalter**, wo es passt mit
Button: „Noch keine Einträge, leg deinen ersten Vermögenswert an“ auf der Übersicht und im
Tab Vermögen (der Button öffnet ein Fenster zum Anlegen), „Noch kein Sparziel“ mit Button auf der
Übersicht, „Schuldenfrei!“ bei den Schulden.

## Demo-Modus (zum Vorführen)

Beim ersten Start führt der Button **„🎬 Erst mal mit Beispieldaten ansehen“** direkt in die Demo.
Sonst schaltet in der Seitenleiste (oben links aufklappen) **🎬 Demo-Modus** realistische Beispieldaten ein: neun
Vermögenswerte in acht Kategorien (vom ETF-Sparplan bis zur Jeansjacke), ein Autokredit und
ein Ratenkauf, ein Sparziel bei 65 % mit Zieldatum in 15 Monaten (knapp verfehlt, damit
man den Vorschlag einer höheren Sparrate sieht), ein Verlauf des Nettovermögens über ein halbes Jahr
(mit Kursrutsch), ein Sparbuch über sechs Monate mit einer Serie von
5 Monaten, Level 4 und 7 von 8 Abzeichen, dazu vier Wünsche (zwei offen, zwei entschieden). Seit gestern gibt es
ein kleines Plus, damit auch die Veränderung im Kopfbereich etwas zeigt.

- Die Beispieldaten liegen in einer **eigenen Datei `demo.db`**. Deine echten Daten in
  `finanzen.db` werden im Demo-Modus weder gelesen noch verändert.
- Jedes Einschalten startet mit frischen Beispieldaten. Beim Vorführen darfst du alles
  ausprobieren, auch Löschen; „↺ Demo zurücksetzen“ stellt den Ausgangszustand wieder her.
- Oben zeigt ein Chip „🎬 Demo-Daten“, dass es nicht deine Zahlen sind.
- Beim Umschalten wird der Chat geleert, weil er sich auf die anderen Daten bezog.

**Wie die Trennung funktioniert:** `db.Database(pfad)` ist ein kleines Objekt, das alle
Funktionen aus `db.py` fest an eine Datei bindet. `app.py` erzeugt pro Durchlauf genau eins
(`data`, echte Daten oder Demo) und spricht nur darüber mit der Datenbank.
Ein früherer Ansatz mit einem globalen Umschalter hatte eine Lücke: Streamlit führt Dialoge
(z. B. „Wirklich löschen?“) später einzeln aus, ohne den Rest des Skripts. Dort griff der
Umschalter nicht, und das Löschen landete in der falschen Datei. Mit dem gebundenen Objekt
behält auch der Dialog die Datei, die beim Öffnen galt. Ein Test sichert das ab.

## Startseite: Dashboard

Der erste Tab **🏠 Übersicht** zeigt auf einen Blick:

- **Nettovermögen** groß im Kopfbereich, mit der **Veränderung** seit dem letzten Tag, an dem
  die App geöffnet wurde (z. B. „▲ +500,00 € (+12,5 %) seit gestern“), und der Aufteilung
  in Vermögen und Schulden. Rechts daneben steht das **Spargeld**, das für Level und Sparziel zählt
- vier einheitliche Karten (Icon, Titel, Wert, Zusatzinfo): **Vermögen**, **Schulden**,
  **Sparziel-Fortschritt** und **Level**, jeweils mit eigener Akzentfarbe aus dem Designsystem
- Die Karten stehen je nach Platz zu viert, zu zweit oder untereinander. Entscheidend ist die
  Breite des Inhaltsbereichs, nicht die des Fensters (CSS-Container-Abfragen in
  `styles/app.css`), deshalb passt es auch mit offener Seitenleiste

Darunter steht **🏠 Dein Zimmer**, ein Pixel-Art-Zimmer mit deiner Figur. Jedes Möbelstück
steht für einen Teil deines Vermögens:

| Möbelstück | Kategorien |
|---|---|
| 👕 Kleiderschrank | Kleidung, Sneaker |
| 🃏 Sammlerregal | Sammelkarten, Collectibles |
| 📈 Trading-PC | Depot, Krypto |
| 🏦 Schatztruhe | Bankkonto |
| 🚗 Garage | Auto |

- Möbel ohne Einträge sind blass und leer; sobald du etwas einträgst, füllen sie sich
  (Sneaker auf dem Schrank, Karten im Regal, Kurs auf dem Bildschirm, Münzen auf der Truhe,
  Auto in der Garage)
- Ein Klick auf ein Möbelstück (oder die Legende darunter) öffnet einen Dialog mit den
  Einträgen darin und einem Formular, das nur die passenden Kategorien anbietet
- Nachts (dunkle Variante) stehen Mond und Sterne im Fenster, tagsüber Sonne und Wolke
- **Das Zimmer wächst mit deinem Level.** Auf Level 1 ist es noch kahl, jedes weitere Level
  bringt etwas dazu. Unter dem Bild steht, was als Nächstes kommt und wie viel noch fehlt;
  beim Aufstieg feiert die App das neue Teil mit („Neu in deinem Zimmer: ✨ Lichterkette“)

  | Level | Neu im Zimmer |
  |---|---|
  | 2 | 🖼️ Kurs-Poster |
  | 3 | 🪴 Zimmerpflanze |
  | 4 | 🧶 Teppich |
  | 5 | ✨ Lichterkette (blinkt) |
  | 6 | 🏙️ Skyline im Fenster, nachts mit erleuchteten Fenstern |
  | 7 | 👑 Kronleuchter und eine Krone für deine Figur |
- Die Grafik ist selbst gezeichnet: eine SVG aus kleinen Rechtecken, eingebunden über die
  offizielle Komponenten-API `st.components.v2` (`home_scene.py`). Die Möbel sind echte
  Buttons, also auch per Tastatur erreichbar
- Welches Möbelstück welche Kategorien hält, steht in `logic.ROOMS`; ein Test prüft, dass
  jede Kategorie genau einem Möbelstück gehört

Danach folgt die Gamification:

- **Es zählt dein Spargeld:** Bankkonto, Depot und Krypto minus Schulden (`logic.savings_total`).
  Früher zählte das ganze Nettovermögen. Dann hätte ein teurer Sneaker-Eintrag das Level erhöht,
  und eine Spar-App hätte Konsum belohnt
- **XP-Leiste** zum nächsten Level mit „noch X € bis Level Y“ und allen sieben Level als
  Stufen (erreicht, aktuell hervorgehoben, noch offen in Grau)
- **Abzeichen-Galerie:** freigeschaltete Abzeichen farbig mit Leuchten, gesperrte grau
  mit 🔒 und einem Hinweis, wie man sie bekommt
- **Feier** beim Erreichen eines neuen Levels oder Abzeichens: Ballons, Hinweis-Meldungen,
  ein Banner auf der Übersicht und eine „NEU“-Marke mit kurzer Animation am Abzeichen.
  Gefeiert wird jeder Erfolg genau einmal: Was schon gefeiert wurde, steht in der Tabelle
  `settings`. Fällt das Level durch neue Schulden und steigt dann wieder, gibt es keine zweite
  Feier, erst ein neuer Rekord zählt. Wer im Betriebssystem „Bewegung reduzieren“ eingestellt
  hat, sieht die CSS-Animationen nicht

Für die Veränderung speichert die App einmal pro Tag den Stand des Nettovermögens
(Tabelle `net_worth_history`). Am ersten Tag gibt es noch keinen Vergleichswert.
Prozent werden nur angezeigt, wenn der frühere Wert positiv war.

### Deine Figur und ihre Haustiere

Über **🎨 Figur gestalten** wählst du Name, Haut, Frisur, Haarfarbe, Shirt und ein Extra (Brille, Cap,
Kopfhörer). Die Vorschau zeigt jede Änderung sofort.

Haustiere kann man nicht kaufen, nur ersparen. Es zählt die **längste** Serie, die du je hattest:

| Monate in Folge gespart | Haustier |
|---|---|
| 1 | 🐹 Hamster |
| 3 | 🐱 Katze |
| 6 | 🐶 Hund |
| 12 | 🐲 Drache |

Reißt die Serie, bleibt dein Tier trotzdem bei dir. Die App soll motivieren und nicht bestrafen.

### Dein Verlauf

Aus denselben Tageswerten zeichnet die Übersicht unter den Karten den **Verlauf des
Nettovermögens**:

![Verlauf des Nettovermögens über sechs Monate mit Rekord-Stern](docs/screenshots/verlauf.jpg)

- Zeitraum wählbar: **30 Tage, 6 Monate, 1 Jahr oder alles**
- Darüber steht die Veränderung im Zeitraum und der **Rekord** (höchster Stand mit Datum),
  im Diagramm als ⭐ markiert
- Es gibt nur Werte für Tage, an denen die App geöffnet wurde; Lücken verbindet die Linie.
  Am ersten Tag steht statt der Kurve ein kurzer Hinweis
- Achsen im deutschen Format (`21.000 €`, `01.11.`)
- Die Auswahl des Zeitraums und die Kennzahlen kommen aus `logic.history_in_range` und
  `logic.history_summary`, beide getestet

## Sparen: Sparbuch, Monatsbalken und Serie

Der Tab **🐷 Sparen** macht aus dem Vermögens-Stand ein aktives Sparen: Du trägst ein,
wann Geld dazukommt oder rausgeht.

![Sparbuch mit Monatskarte, Serie und Diagramm der letzten 6 Monate](docs/screenshots/sparen.jpg)

- **Einträge** mit Betrag, Datum, Notiz und Richtung (💰 eingezahlt oder 💸 entnommen)
- **Optional auf ein Konto buchen** (Bankkonto, Depot, Krypto): Dann ändert sich der Wert
  dieses Vermögenswerts gleich mit. Eintrag und Kontobewegung passieren in **einer
  Transaktion**; löscht man den Eintrag, wird die Buchung zurückgenommen
- **Monatskarte:** was diesen Monat rein- und rausging und wie viel Prozent der Sparrate aus
  dem Sparziel schon geschafft sind. Ist die Sparrate erreicht, gibt es eine eigene Meldung
- **🔥 Serie:** wie viele Monate in Folge du im Plus warst. Der laufende Monat zählt, sobald
  er im Plus ist; solange er läuft, reißt die Serie noch nicht. Die Serie steht auch in der
  Kopfzeile, ab 3 Monaten gibt es das Abzeichen **Dranbleiber**
- **Diagramm der letzten 6 Monate:** Einzahlungen nach oben, Entnahmen nach unten, die Linie
  zeigt, was übrig blieb, gestrichelt die Sparrate
- Die Rechnungen (`savings_by_month`, `saving_streak`) stehen in `logic.py` und sind getestet,
  auch über den Jahreswechsel

### Abo-Check

Weiter unten im selben Tab stehen deine laufenden Abos. Kleine Beträge fallen im Alltag kaum auf, hier
siehst du sie zusammen: pro Monat, pro Jahr, in Arbeitsstunden (mit eingetragenem Stundenlohn) und was in
10 Jahren daraus werden könnte.

![Abo-Check: Kosten pro Monat und Jahr, Wert in 10 Jahren und die Liste der Abos](docs/screenshots/abo-check.jpg)

- **Kündigen:** Den Vertrag kündigst du beim Anbieter, in der App hältst du es fest. Auf Wunsch steigt
  deine Sparrate gleich um den Betrag, in derselben Transaktion
- Jährliche Abos werden auf den Monat umgerechnet, damit man sie vergleichen kann

## Jahresrückblick

Im Dezember und Januar weist die Startseite darauf hin, sonst liegt er im Tab **🐷 Sparen**. Im Januar
zeigt er das vergangene Jahr. Seite für Seite siehst du, was du gespart hast, deinen besten Monat,
deine überdachten Wünsche und deinen Spartyp (Marathon, Comeback, Adlerauge, Sprint oder Startklar).

Am Ende steht eine **Karte zum Teilen**, die du als PNG speichern kannst:

- Beträge und Level sind **standardmäßig ausgeblendet**. Auch das Level würde verraten, wie viel du
  ungefähr hast, und mit ihm die Krone ab Level 7
- Das Bild entsteht im Browser auf deinem Rechner. Hochgeladen wird nichts

## Wünsche: erst nachdenken, dann kaufen

Viele Apps wollen, dass du mehr ausgibst. Der Tab **🛒 Wünsche** macht das Gegenteil: Er zeigt vor
einem Kauf, was er wirklich kostet, und gibt dir 30 Tage Bedenkzeit.

![Kauf-Check: Sparzeit, Arbeitszeit und Wert in 10 Jahren](docs/screenshots/wuensche.jpg)

- **Kauf-Check:** Preis eintippen und sehen, wie lange du dafür sparst, wie viele Stunden du dafür
  arbeitest (wenn du deinen Stundenlohn einträgst), was in 10 Jahren daraus werden könnte, um wie
  viele Tage sich dein Sparziel verschiebt und ob du ein Level verlierst
- **30 Tage Bedenkzeit:** Der Wunsch kommt auf die Liste, ein Balken zeigt die Wartezeit. Ist sie
  vorbei, erinnert dich ein 🔔 in der Kopfzeile
- **Entscheiden:** Kaufen oder verzichten, beides ist in Ordnung. Auf Wunsch kommt der Betrag gleich
  ins Sparbuch und auf ein Konto, alles in einer Transaktion
- **Abzeichen „Gut überlegt“ 🧘:** Belohnt wird das Nachdenken, nicht der Verzicht. Es zählt also
  auch, wenn du nach 30 Tagen kaufst
- **Nicht ausgegeben:** Die App zählt mit, wie viel du durch Verzicht behalten hast. Das bringt keine
  XP, denn nicht ausgegeben ist noch nicht gespart

## Zukunft: die Zeitreise

Im Tab **🔮 Zukunft** schiebst du einen Regler bis zu 40 Jahre nach vorn. Das Pixel-Zimmer richtet
sich nach dem Level von dann ein, und deine Figur altert mit (graue Schläfen ab 45, Brille ab 55,
graue Haare ab 65), wenn du dein Geburtsjahr einträgst.

![Stationen und Diagramm mit und ohne Rendite](docs/screenshots/zukunft-weg.jpg)

- **Großer Betrag oben:** Spargeld zum gewählten Zeitpunkt, davon Rendite, und was es nach heutigen
  Preisen wert wäre
- **Deine Stationen:** wann du welches Level und dein Sparziel erreichst, mit deinem Alter
- **Dein Weg dorthin:** Diagramm mit und ohne Rendite. So sieht man den Zinseszins
- **🎲 Glück und Pech:** Kurse steigen nicht gleichmäßig. Der Schalter spielt die Zukunft 2.000-mal mit
  zufälligen Schwankungen durch (Monte-Carlo-Simulation) und zeigt eine Spanne statt einer Linie

  ![Glück und Pech: Band zwischen schlechtem und gutem Verlauf](docs/screenshots/glueck-pech.jpg)

- **Was Warten kostet:** wie viel am Ende fehlt, wenn du erst in 5 Jahren anfängst
- **Annahmen** (Rendite 5 %, Inflation 2 %, Sparrate ins Depot oder aufs Konto) sind änderbar.
  Der Assistent rechnet mit denselben Werten

**Das ist ein Rechenbeispiel, keine Prognose.** Bewusst vereinfacht: Nur das Depot bekommt eine
Rendite, Krypto und Bankkonto bleiben gleich, Schulden ändern sich nicht, Steuern und Gebühren fehlen.
Die Schwankung (15 % im Jahr) ist eine grobe Annahme für einen breiten Aktien-ETF, echte Krisen können
härter ausfallen. Der Tab Sparziel rechnet weiter ohne Rendite, also vorsichtiger.

## Funktionen (Etappe 2): KI-Finanzassistent

- Neuer Tab **✨ Assistent** mit Chat. Fragen in normaler Sprache, z. B.
  „Wie lange brauche ich noch bis 50.000 €?“ oder „Wie ist mein Vermögen verteilt?“
- Läuft über die Claude API (Modell `claude-sonnet-5-5`, Python-SDK `anthropic`) oder, nur für
  dich privat, über dein eigenes Claude-Abo (siehe [Einrichten](#assistent-einrichten))
- Claude bekommt zu jeder Frage den aktuellen Datenstand aus der App
- **Alle Zahlen rechnet `logic.py`**, nicht das Sprachmodell. Unter jeder Antwort zeigt
  „🧮 So hat die App gerechnet“, welche Rechnung gelaufen ist
- Antwortet auf Deutsch, freundlich und **ohne konkrete Anlageempfehlungen**
- Der Chatverlauf bleibt erhalten, bis du die Seite neu lädst oder „Chat leeren“ klickst
- **Aussehen:** Sprechblasen wie in einem Messenger: deine Fragen rechts in Lila, die
  Antworten links mit einem eigenen, schlichten Avatar (ein Funkeln auf dem Farbverlauf der App,
  als SVG gezeichnet). Beispielfragen stehen als anklickbare **Chips** direkt über dem
  Eingabefeld. Während die Antwort kommt, zeigt eine Blase drei hüpfende Punkte. „So hat die
  App gerechnet“ ist ein kleiner, kompakter Aufklapper am Ende der Antwort

## Funktionen (Etappe 3): Schulden

- Neuer Tab **💳 Schulden**: Name, Art (Kredit, Ratenkauf, Dispo, Studienkredit,
  Privat geliehen, Sonstiges) und offener Betrag; jeder Eintrag lässt sich wie ein
  Vermögenswert bearbeiten (✏️) und löschen (🗑️)
- **Nettovermögen = Vermögen − Schulden**, angezeigt auf der Startseite. Der Schulden-Tab
  zeigt, was offen ist und wie hoch das Nettovermögen ohne Schulden wäre. Es kann auch negativ sein
- Schulden senken auch das Spargeld und damit Level, Sparziel-Fortschritt und Restdauer;
  das Diagramm und die Kategorie-Anteile zeigen das Vermögen ohne Schulden
- Der Assistent kennt die Schulden und unterscheidet Vermögen und Nettovermögen
- Der Assistent nutzt jetzt `claude-sonnet-5-5` statt Opus (etwa halbe Kosten pro Token)
- Automatische Tests mit `pytest` (siehe unten)

## Assistent einrichten

Es gibt zwei Wege. Ohne einen davon funktioniert der Rest der App ganz normal.

| | API-Key | Eigenes Claude-Abo |
|---|---|---|
| Für wen | alle, auch wenn andere die App nutzen | nur du selbst, auf deinem Rechner |
| Kosten | pro Frage, über die Claude Console | keine Extra-Rechnung, zählt gegen dein Abo-Limit |
| Technik | `anthropic` (Claude API) | `claude-agent-sdk` (Claude Code im Hintergrund) |

### Weg 1: API-Key (Standard)

1. Erstelle einen API-Key unter https://platform.claude.com/settings/keys
2. Kopiere `.env.example` nach `.env` und trage den Key ein:
   ```
   ANTHROPIC_API_KEY=sk-ant-...
   ```
3. App neu starten

`.env` steht in `.gitignore` und kommt nie ins Repo. Ohne Key funktioniert die App
ganz normal, nur der Assistent zeigt dann eine Anleitung, und Eingabefeld und Chips sind gesperrt.

### Weg 2: eigenes Claude-Abo (nur privat)

1. Einmal anmelden (im Projektordner, der Login öffnet sich im Browser):
   ```powershell
   .venv\Lib\site-packages\claude_agent_sdk\_bundled\claude.exe auth login
   ```
2. In der `.env` diese Zeile eintragen:
   ```
   ASSISTENT_ZUGANG=abo
   ```
3. App neu starten

Achte beim Anmelden darauf, welches Konto du auswählst: Mit einem Team- oder Firmenkonto laufen
deine Finanzfragen über diese Organisation. Prüfen kannst du es mit `… claude.exe auth status`
(`subscriptionType`).

Die App sieht dein Passwort nie; den Login verwaltet Claude Code selbst. Ein vorhandener API-Key
wird in diesem Modus nicht benutzt. Claude darf dabei nur die vier Rechen-Tools der App aufrufen,
keine Dateien lesen und keine Befehle ausführen.

**Wichtig:** Das ist nur für dich gedacht. Laut
[Anthropic](https://code.claude.com/docs/en/legal-and-compliance) dürfen Entwickler ihren Nutzern
keinen claude.ai-Login anbieten. Sobald andere die App benutzen, gilt Weg 1.

**Datenschutz:** Wenn du den Assistenten nutzt, werden deine erfassten Vermögenswerte
und Schulden (jeweils Name, Kategorie, Betrag), dein Sparziel, deine offenen Wünsche (Name, Preis),
deine Annahmen zu Rendite und Inflation und deine Frage an die Claude API von Anthropic
gesendet. Geburtsjahr, Stundenlohn und Abos werden nicht gesendet. Ohne Nutzung des Assistenten verlässt nichts deinen Rechner.

## Datensicherung

Deine Daten liegen nur auf deinem Rechner. In der Seitenleiste kannst du sie als Datei speichern und
wieder einspielen, zum Beispiel auf einem neuen Rechner.

- Eine Sicherung wird **erst geprüft**: Aufbau, Zahlen, Datumsangaben, Kategorien, Einstellungen. Stimmt
  etwas nicht, bleibt alles, wie es ist
- Beim Einspielen werden alle Daten ersetzt, in einer Transaktion. Der alte Stand bleibt als
  `finanzen-vor-import-….db` im Datenordner. Diese Dateien löscht die App nicht von selbst
- Die Datei ist **nicht verschlüsselt**. Leg sie nur dort ab, wo sie sonst niemand liest
- Im Demo-Modus gibt es die Sicherung nicht, damit Beispieldaten nie deine echten ersetzen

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

Die App öffnet sich unter http://localhost:8501. Sie ist nur auf deinem Rechner erreichbar, nicht
im WLAN, weil sie kein Passwort hat (`address = "localhost"` in `.streamlit/config.toml`).

## Tests

```bash
python -m pytest
```

Die Tests liegen in `tests/` und brauchen weder einen API-Key noch Internet:

- `test_logic.py`: alle Rechnungen, z. B. Nettovermögen mit Schulden, Aufrunden der Monate,
  negatives Nettovermögen
- `test_db.py`: Speichern, Lesen, Bearbeiten, Löschen in einer frischen Test-Datenbank, Ablehnen negativer
  Beträge und das Nachrüsten der Schulden-Tabelle in einer alten Datenbank
- `test_assistant.py`: Datenkontext, Tools, Fehlerfälle und die Tool-Schleife mit einem
  simulierten Claude statt der echten API
- `test_abo.py`: Zugang über das Claude-Abo mit einem simulierten Agent SDK: Verlauf, erlaubte
  Tools, Fehlermeldungen
- `test_app.py`: klickt sich ohne Browser durch die Oberfläche (Streamlits `AppTest`): alle Tabs,
  leere App, Zeitreise, Kauf-Check, Entscheidung mit Buchung, Wechsel aus dem Demo-Modus
- `test_character.py`: Figur (jede Frisur mit jedem Extra), Haustiere nur bei passender Serie, die
  Karte verrät ohne Freigabe weder Beträge noch Level
- `test_backup.py`: Jede Tabelle kommt aus der Sicherung zurück, beschädigte und fremde Dateien werden
  abgelehnt, ein Fehler beim Einspielen ändert nichts
- `test_theme.py`: Designsystem, `config.toml` und CSS passen zusammen
- `test_demo.py`: Beispieldaten sind vollständig (Kategorien, Kredit, Sparziel, Abzeichen),
  starten jedes Mal frisch und berühren nie die echte Datenbank; `db.Database` bleibt an
  seine Datei gebunden

## Designsystem

Alle Gestaltungswerte stehen als **Design-Tokens** in `theme.py`. Von dort gehen sie an drei Stellen:

| Ziel | Wie |
|---|---|
| Eigene HTML-Bausteine (Karten, Listen, Abzeichen) | `theme.css_variables()` erzeugt CSS-Variablen, `styles/app.css` benutzt nur diese |
| Streamlit-Bausteine (Buttons, Eingabefelder, Tabs) | `.streamlit/config.toml` mit denselben Werten |
| Plotly-Diagramme | lesen die Python-Werte direkt |

`tests/test_theme.py` prüft, dass `config.toml` zu `theme.py` passt, dass `app.css` keine
festen Farben und keine undefinierten Variablen enthält und dass beide Varianten gut
lesbar sind (Kontrast nach WCAG: Haupttext mindestens 7 : 1, Nebentext mindestens 4,5 : 1).

**Hell und Dunkel**

Es gibt zwei Farbpaletten (`PALETTES["dark"]` und `PALETTES["light"]`) mit denselben Namen.
Das Stylesheet ist für beide gleich; nur die Werte der CSS-Variablen wechseln.

- **Umschalten:** im Menü **⋮** oben rechts: *Light*, *Dark* oder *System* (folgt dem Gerät).
  Die Seitenleiste zeigt unter „🌗 Darstellung“, welche Variante aktiv ist, und wo man sie wechselt.
  Ein eigener Schalter direkt in der Seitenleiste ist nicht möglich: Streamlit bietet keinen
  Weg, sein Theme aus Python heraus zu ändern. Das ginge nur über Eingriffe in Streamlits
  interne Speicherung, und das wäre bei jedem Update fehleranfällig.
- **Mitziehen ohne Verzögerung:** Beim Wechsel im Menü startet Streamlit das Skript nicht neu.
  Ein unsichtbarer Baustein über Streamlits offizielle Komponenten-API (`st.components.v2`)
  läuft bei jedem Theme-Wechsel, liest die Hintergrundfarbe der App und meldet die neue
  Variante an Python. Danach bekommen Karten, Ring, Chat und Diagramme sofort die passenden Farben.
- **Diagramme:** Plotly bekommt Schriftfarbe und Trennlinien aus der aktiven Palette.

**Farben** (dunkel / hell)

| Token | Dunkel | Hell | Verwendung |
|---|---|---|---|
| `primary` | `#8B5CF6` | `#7C3AED` | Buttons, aktive Tabs, freigeschaltete Abzeichen |
| `primary_strong` | `#7C3AED` | `#6D28D9` | Flächen mit weißer Schrift (eigene Chat-Blasen) |
| `accent` | `#EC4899` | `#DB2777` | Verläufe, Hervorhebungen |
| `success` | `#22C55E` | `#16A34A` | Erfolg, Fortschritt |
| `warning` | `#F59E0B` | `#D97706` | Hinweise |
| `danger` | `#F43F5E` | `#E11D48` | Schulden, Fehler |
| `info` | `#38BDF8` | `#0284C7` | neutrale Infos |
| `bg` | `#0F1020` | `#F6F6FB` | Seitenhintergrund |
| `surface` | `#1C1D3A` | `#FFFFFF` | Karten |
| `border` | `#2E2F55` | `#DCDCEC` | Rahmen, Balken-Hintergrund |
| `text` / `muted` | `#F4F4FF` / `#A5A6D6` | `#1B1C3A` / `#5D5E86` | Haupttext, Nebentext |

Jede Vermögenskategorie hat zusätzlich eine feste Farbe (`CATEGORY_COLORS` in `theme.py`)
und ein festes Icon (`CATEGORIES` in `logic.py`). Beide werden überall gleich benutzt: im
Donut-Diagramm, auf den Kategorie-Kacheln (farbige Oberkante und Anteilsbalken) und auf den
Karten der Vermögensliste (farbiger Rand, eingefärbtes Icon, Etikett). Ein Test prüft, dass
jede Kategorie eine Farbe hat. Rot ist den Schulden vorbehalten und kommt bei keiner Kategorie vor.

**Schrift:** Poppins (400, 600, 800), Größen `xs` 0,75 rem bis `2xl` 2,2 rem.
**Abstände:** 4er-Raster, `space-1` 4 px bis `space-6` 32 px.
**Radien:** `sm` 10 px, `md` 14 px (Buttons, Felder, Listen), `lg` 20 px (Karten), `xl` 24 px (Kopfbereich), `pill`.
**Schatten:** `card` (dezent), `glow` (violettes Leuchten für Abzeichen), `hero` (Kopfbereich);
in der hellen Variante deutlich sanfter.

Neue Gestaltung bitte immer über Tokens: Wert in `theme.py` ergänzen, in `app.css` per
`var(--…)` benutzen, nie feste Farben ins CSS oder in `app.py` schreiben.

**Handy-Ansicht** (geprüft bei 390 px Breite, Regeln im Block `@media (max-width: 640px)`
am Ende von `app.css`; ab dieser Breite stapelt Streamlit die Spalten untereinander):

- **Tabs** brechen auf mehrere Zeilen um, die Chips darüber sind kleiner, statt seitlich zu scrollen. Sonst wäre der Assistent
  hinter dem Rand versteckt.
- **Überschriften** sind kleiner, damit sie nicht über drei Zeilen laufen.
- **Listeneinträge:** Der Betrag steht unter dem Namen, sodass der Name die ganze Breite
  bekommt (vorher war für „ETF-Sparplan“ nur Platz für „ETF-“).
- **Kennzahl-Karten** bekommen Abstand, wenn sie untereinander stehen.
- **Beispielfragen** im Chat dürfen umbrechen statt mit „…“ zu enden.
- **Donut-Diagramm** ohne Legende: Die Kategorie-Kacheln darunter zeigen dieselbe Information.
  So bleibt der Ring auf jeder Breite groß, und Prozentzahlen stehen nur auf Stücken ab 4 %.

**Bedienmuster:** Jeder Daten-Tab ist gleich aufgebaut. Oben steht die Überschrift mit genau
einem Aktions-Button rechts daneben („➕ Vermögenswert hinzufügen“, „➕ Schuld eintragen“,
„✏️ Ziel ändern“; Funktion `section_header` in `app.py`). Formulare öffnen sich als Dialog,
statt dauerhaft eine Spalte zu belegen, und jede Liste hat pro Eintrag ✏️ und 🗑️.
Warum das so ist, steht im [Design-Review](docs/design-review.md).

## Projektaufbau

| Datei | Aufgabe |
|---|---|
| `app.py` | Die Oberfläche: Formulare, Kennzahlen, Diagramm, Fortschrittsbalken, Abzeichen, Chat |
| `logic.py` | Reine Rechenlogik: Vermögen, Möbel und Einrichtung pro Level im Pixel-Zimmer, Sparbuch pro Monat und Serie, Zeiträume und Rekord im Verlauf, Schulden, Nettovermögen, Monate bis zum Ziel, nötige Sparrate, Plan bis zum Zieldatum, Meilensteine, gesparte Monate bei anderer Rate, Zeitreise mit Rendite und Inflation, Simulation mit Schwankungen, Abo-Kosten, Kauf-Check und Bedenkzeit, Level, Abzeichen, Euro-Formatierung |
| `db.py` | Datenbankzugriff: Tabellen anlegen, Vermögen und Schulden speichern, lesen, ändern und löschen, Sparziel speichern, Sparbuch mit Kontobuchung, Wunschliste, Abos; `Database` bindet alles an eine Datei |
| `backup.py` | Datensicherung: Export als JSON, Prüfung und Einspielen |
| `character.py` | Deine Figur: Auswahlmöglichkeiten, Prüfung der gespeicherten Werte und die Zeichnung samt Haustieren |
| `recap_card.py` | Die Karte zum Jahresrückblick: baut das Bild als SVG und speichert es im Browser als PNG |
| `home_scene.py` | Das Pixel-Zimmer auf der Startseite und in der Zeitreise: SVG-Grafik, Klickflächen und die Komponente, die Klicks an Python meldet |
| `demo.py` | Beispieldaten für den Demo-Modus, in eigener Datei `demo.db` |
| `tests/` | Automatische Tests mit pytest |
| `assistant.py` | KI-Anbindung: Systemprompt, Datenkontext, Rechen-Tools, Aufruf der Claude API, Fehlermeldungen |
| `abo.py` | Zweiter Weg zu Claude: über das eigene Abo mit dem Claude Agent SDK, nur für private Nutzung |
| `theme.py` | Designsystem: Farben, Schrift, Abstände, Radien, Schatten als Tokens |
| `styles/app.css` | Zentrales Stylesheet, benutzt nur die Tokens als CSS-Variablen |
| `.streamlit/config.toml` | Theme für Streamlits eigene Bausteine (Werte aus `theme.py`) |
| `.env.example` | Vorlage für die `.env`-Datei mit API-Key oder Abo-Schalter |
| `docs/` | [Anleitung zum Projekt](docs/ANLEITUNG.md), Design-Review und Screenshots für dieses README |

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

- **Datenkontext:** Bei jeder Frage geht ein frischer JSON-Block mit Vermögen, Schulden,
  Nettovermögen, Kategorien samt Anteil, allen Vermögenswerten und Schulden und dem Sparziel (inkl. fehlendem Betrag,
  Fortschritt und Monaten bis zum Ziel) mit. Alle Werte darin berechnet `logic.py`.
- **Tools:** Für Fragen, deren Antwort nicht schon im Kontext steht, hat Claude vier Werkzeuge:
  `berechne_monate_bis_betrag` (Dauer bis zu einem beliebigen Betrag),
  `berechne_noetige_sparrate` (Sparrate für einen Betrag in N Monaten), `berechne_zukunft`
  (Spargeld in N Jahren mit Rendite und Inflation) und `pruefe_kauf` (Folgen eines Kaufs). Claude entscheidet,
  wann es sie aufruft; ausgeführt werden sie lokal in Python.
- **Systemprompt:** legt Rolle, Umgang mit den Daten, das Rechenverbot, die Grenze zur
  Anlageberatung und den Stil fest (siehe `SYSTEM_PROMPT` in `assistant.py`).
- **Sicherheitsnetz:** Lehnt das Modell eine Anfrage in bestimmten Sicherheitskategorien ab,
  beantwortet die API sie automatisch mit einem Ersatzmodell (`fallbacks="default"`).
- **Modell und Effort:** `claude-sonnet-5-5` mit Effort `medium` (Konstanten `MODEL` und
  `EFFORT` oben in `assistant.py`).

## Wie die Berechnung funktioniert

- **Vermögen** = Summe aller erfassten Werte.
- **Nettovermögen** = Vermögen − Schulden. Es kann negativ sein.
- **Kategorie-Anteile** beziehen sich auf das Vermögen ohne Schulden, damit sie zusammen 100 % ergeben.
- **Spargeld** = Bankkonto + Depot + Krypto − Schulden. Sneaker, Sammlerstücke, Kleidung und Auto
  zählen nicht. Danach richten sich Level, Abzeichen und Sparziel.
- **Monate bis zum Ziel** = (Ziel − Spargeld) ÷ Sparrate, **aufgerundet**.
  Beispiel: 4.700 € auf Konto und Depot, 420 € in Sneakern, 620 € Schulden, Ziel 12.000 €,
  250 € pro Monat → Spargeld 4.080 € → 7.920 € fehlen → 7.920 ÷ 250 = 31,68 → **32 Monate**.
  Ist das Ziel schon erreicht, sind es 0 Monate. Bei einer Sparrate von 0 € wird es nie erreicht.
- **Zeitreise:** Monat für Monat wächst das Depot um die Monatsrendite, dann kommt die Sparrate dazu.
  Die Monatsrendite ist die 12. Wurzel: (1 + 5 %)^(1/12), damit im Jahr genau 5 % herauskommen.
  Beispiel (Demo): 13.040 € Spargeld, 400 € pro Monat, 5 % → nach 10 Jahren 80.697 €, davon 19.657 € Rendite.
- **Glück und Pech:** Jeder Monat bekommt eine zufällige Rendite, in der Mitte die angenommene. Von 2.000
  Verläufen zeigt die App den Wert, unter dem 10 % liegen (Pech), die Mitte und den, über dem 10 % liegen
  (Glück). Beispiel (Demo, 10 Jahre): 55.600 €, 80.700 € und 120.900 €.
- **Kaufkraft** = Betrag ÷ (1 + Inflation)^Jahre.
- **Sparzeit eines Wunsches** = Preis ÷ Sparrate, in Tage umgerechnet und aufgerundet. 549 € bei 400 € → 42 Tage.

## Datenbank

Acht Tabellen in `finanzen.db`:

- `assets`: `id`, `name`, `category`, `value`, `created_at`
- `debts`: `id`, `name`, `category`, `amount` (positiv gespeichert), `created_at`
- `net_worth_history`: `day` (ein Eintrag pro Tag), `value`
- `settings`: `key`, `value` (JSON), z. B. welche Erfolge schon gefeiert wurden und ob das
  Onboarding erledigt ist
- `goal`: genau eine Zeile (`id = 1`) mit `name`, `target`, `monthly_rate`, `deadline` (optional)
- `savings`: `id`, `day`, `amount` (positiv eingezahlt, negativ entnommen, nie 0), `note`,
  `asset_id` (auf welches Konto gebucht, sonst leer)
- `wishes`: `id`, `name`, `price`, `added` (Beginn der Bedenkzeit), `status` (`open`, `bought`,
  `skipped`), `decided` (Tag der Entscheidung)
- `subscriptions`: `id`, `name`, `amount`, `cycle` (`monthly`, `yearly`), `cancelled` (Tag der Kündigung,
  leer solange das Abo läuft)

Fehlende Tabellen legt die App beim Start an, eine Datenbank aus Etappe 1 oder 2 bekommt
die Schulden-Tabelle also automatisch dazu. Fehlt einer älteren Datenbank die Spalte
`deadline`, ergänzt `init_db` sie mit `ALTER TABLE` (eine kleine Migration, die Daten bleiben). Die Datei ist per `.gitignore` vom Repo
ausgeschlossen, damit deine persönlichen Zahlen nicht auf GitHub landen.
Zum Zurücksetzen einfach `finanzen.db` löschen. Der Demo-Modus benutzt dieselben Tabellen
in einer eigenen Datei `demo.db` (ebenfalls nicht im Repo).
