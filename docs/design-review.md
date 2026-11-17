# Design-Review

Kritischer Blick auf die ganze App aus Sicht eines UX-Designers: Was ist inkonsistent,
unklar oder überladen? Geprüft mit den Beispieldaten des Demo-Modus, auf dem Laptop
(1024 px mit offener Seitenleiste), auf dem Handy (390 px) und in beiden Farbvarianten.

Die Punkte sind nach Wichtigkeit geordnet. Die fünf wichtigsten sind behoben.

## Behoben

### 1. Schulden-Tab bricht auf Laptop-Breite

**Problem:** Rechts neben dem Formular standen drei Bilanz-Karten in einer schmalen Spalte.
Die Beträge liefen über den Kartenrand („25.670,0…“), Überschriften brachen mitten im Wort
(„VERMÖ-GEN“), und die Namen der Schulden wurden auf „A…“ und „Ha…“ gekürzt.
Die Bilanz wiederholte außerdem nur Zahlen, die schon auf der Startseite stehen.

**Lösung:** Der Tab nutzt die volle Breite. Statt drei Karten gibt es eine Zusammenfassung
mit dem, was nur hier interessant ist: wie viel offen ist und wie hoch das Nettovermögen
ohne Schulden wäre.

### 2. Kein einheitliches Bedienmuster

**Problem:** Vermögen, Schulden und Sparziel hatten ein dauerhaft sichtbares Formular in
der linken Spalte, leere Zustände und Onboarding dagegen Dialoge. Vermögenswerte ließen
sich bearbeiten, Schulden nicht. Wer gelernt hat, wie ein Tab funktioniert, musste beim
nächsten umdenken.

**Lösung:** Jeder Tab ist gleich aufgebaut: Überschrift mit genau einem Aktions-Button
rechts („➕ Vermögenswert hinzufügen“, „➕ Schuld eintragen“, „✏️ Ziel ändern“), das
Formular öffnet sich als Dialog. Jede Liste hat pro Eintrag ✏️ und 🗑️. Neu dafür:
`db.update_debt` mit Test, `section_header` in `app.py`.

### 3. Vermögen-Tab überladen, das Wichtigste ganz unten

**Problem:** Das Formular belegte dauerhaft eine Spalte, daneben standen Donut und acht
Kacheln einzeln untereinander. Die eigentliche Liste kam erst nach langem Scrollen. Die
Überschrift „Neuen Vermögenswert hinzufügen“ brach mitten im Wort um.

**Lösung:** Donut oben, darunter die Kacheln in einem Raster über die volle Breite (am
Handy zwei, am Laptop drei, am großen Bildschirm fünf nebeneinander), danach die Liste.
Der Tab ist dadurch etwa halb so lang.

### 4. Weiße Schrift auf Orange im Kopfbereich

**Problem:** Der Verlauf hinter dem Nettovermögen lief bis Orange. Weiß auf Orange hat nur
etwa 2 : 1 Kontrast, WCAG verlangt für normalen Text 4,5 : 1. Auf dem Handy, wo der Text
weiter nach rechts reicht, war „Schulden“ schlecht lesbar.

**Lösung:** Der Verlauf geht von kräftigem Violett zu dunklem Pink. Ein neuer Test prüft,
dass weiße Schrift auf jeder Farbe des Verlaufs mindestens 4,5 : 1 hat, in beiden Varianten.

### 5. Entwickler-Leiste für Nutzer sichtbar

**Problem:** Oben rechts standen Streamlits „Deploy“-Button und Entwickler-Einträge im
Menü. Für Nutzer ohne Bedeutung, und ein Klick führt aus der App heraus.

**Lösung:** `toolbarMode = "viewer"` in `.streamlit/config.toml`. Das Menü ⋮ bleibt und
zeigt jetzt direkt die drei Knöpfe System, Light und Dark.

### Nebenbei behoben

Auf dem Handy waren zwei Tabs gleichzeitig unterstrichen. Die eigene Markierung aus der
Handy-Überarbeitung war unnötig, weil Streamlits Markierung im Tab selbst sitzt und
auch bei zwei Zeilen richtig mitwandert. Die eigene Markierung ist entfernt.

## Offen

| # | Punkt | Warum nicht jetzt |
|---|---|---|
| 6 | Das Level steht auf der Startseite dreimal: Chip oben, Kennzahl-Karte, eigener Abschnitt | Gestaltungsfrage: Die Karte gehört ins Raster der vier Kennzahlen; besser wäre eine andere vierte Kennzahl |
| 7 | Überschriften wie „Dein Level“ oder „Was wäre, wenn …“ kleben an der Karte darüber | Kleiner Abstandsfehler, schnell zu beheben |
| 8 | Sparziel-Karte: „Eigene Wohnung: Kaution und Möbel: noch 23 Monate“ hat zwei Doppelpunkte | Textdetail, tritt nur bei Zielnamen mit Doppelpunkt auf |
| 9 | Emojis in Überschriften uneinheitlich: Tab-Überschriften mit, Abschnitte wie „Alle Einträge“ ohne | Bewusste Entscheidung nötig, welche Ebene Emojis bekommt |
| 10 | Hell/Dunkel nur über das Menü ⋮ erreichbar | Grenze von Streamlit: Das Theme lässt sich nicht aus Python umschalten |
| 11 | Zahlenfelder starten bei 0,00 und haben +/−-Knöpfe in 10-€-Schritten | Bei großen Beträgen tippt man ohnehin; Feinschliff |
