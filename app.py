"""Streamlit-Oberfläche. Starten mit:  streamlit run app.py

Wichtig zum Verständnis: Streamlit führt dieses Skript bei JEDER Interaktion
(Klick, Formular abschicken) komplett von oben nach unten neu aus.
Deshalb laden wir die Daten jedes Mal frisch aus der Datenbank.
"""

import html
import math
from datetime import date
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st

import assistant
import backup
import character
import db
import demo
import home_scene
import logic
import recap_card
import theme

st.set_page_config(page_title="LevelUp Finanzen", page_icon="🚀", layout="wide",
                   initial_sidebar_state="collapsed")  # dort stehen nur Einstellungen

# ---------------------------------------------------------------------------
# Designsystem einbinden: erst die Variablen aus theme.py, dann das Stylesheet,
# das nur diese Variablen benutzt.
# Hell oder dunkel: Streamlit sagt uns über st.context.theme, welche Variante gerade
# aktiv ist. Danach richten sich unsere CSS-Variablen und die Diagramme.
# ---------------------------------------------------------------------------
#
# Problem: Wechselt man im Menü ⋮ das Theme, startet Streamlit das Skript NICHT neu.
# Unsere Karten blieben dann in der alten Variante. Deshalb gibt es einen kleinen,
# unsichtbaren Baustein (offizielle Komponenten-API von Streamlit): Sein JavaScript läuft
# bei jedem Theme-Wechsel neu, prüft die Hintergrundfarbe der App und meldet die neue
# Variante an Python, falls sie nicht zu unserer passt. Das löst einen Neustart aus.
THEME_SYNC_JS = """
export default function ({ data, setTriggerValue }) {
    const app = document.querySelector('[data-testid="stApp"]');
    if (!app) return;
    const [r, g, b] = getComputedStyle(app).backgroundColor.match(/\\d+/g).map(Number);
    const actual = 0.299 * r + 0.587 * g + 0.114 * b > 128 ? "light" : "dark";
    if (actual !== data.mode) setTriggerValue("mode", actual);
}
"""
theme_sync = st.components.v2.component("theme_sync", js=THEME_SYNC_JS)

if "theme_mode" not in st.session_state:
    st.session_state["theme_mode"] = "light" if st.context.theme.type == "light" else "dark"
with st.sidebar:
    reported = theme_sync(data={"mode": st.session_state["theme_mode"]}, key="theme_sync",
                          on_mode_change=lambda: None).mode
if reported:  # nur in dem Durchlauf gesetzt, den der Baustein ausgelöst hat
    st.session_state["theme_mode"] = reported
theme_mode = st.session_state["theme_mode"]
palette = theme.colors(theme_mode)
CSS_FILE = Path(__file__).parent / "styles" / "app.css"
st.markdown(
    f"<style>\n{theme.css_variables(theme_mode)}\n{CSS_FILE.read_text(encoding='utf-8')}\n</style>",
    unsafe_allow_html=True,
)


# Plotlys Werkzeugleiste (Zoom, Foto ...) ausblenden: Sie verdeckt auf dem Handy die Legende.
CHART_CONFIG = {"displayModeBar": False}


def card(label, value, sub="", extra_html="", compact=False):
    """Kleine Kennzahl-Karte als HTML. extra_html wird unten in die Karte eingefügt (z. B. ein Balken)."""
    css_class = "card compact" if compact else "card"
    st.markdown(
        f'<div class="{css_class}"><div class="label">{label}</div>'
        f'<div class="value">{value}</div><div class="sub">{sub}</div>{extra_html}</div>',
        unsafe_allow_html=True,
    )


def bar_html(fraction, big=False):
    """HTML für einen Fortschrittsbalken mit Farbverlauf. fraction liegt zwischen 0 und 1."""
    css_class = "bar big" if big else "bar"
    return f'<div class="{css_class}"><div style="width:{fraction * 100:.1f}%"></div></div>'


def stat_card_html(icon, title, value, info, tone, extra_html=""):
    """Einheitliche Dashboard-Karte: Icon, Titel, Wert, Zusatzinfo.

    tone ist der Name einer Farbe aus theme.PALETTES (z. B. "success") und färbt Icon und Akzentlinie.
    """
    return (
        f'<div class="stat-card" style="--tone: var(--color-{tone})">'
        f'<div class="stat-head"><span class="stat-icon">{icon}</span>'
        f'<span class="stat-title">{title}</span></div>'
        f'<div class="stat-value">{value}</div>'
        f'<div class="stat-info">{info}</div>{extra_html}</div>'
    )


def change_text(current, previous, today):
    """Text für die Veränderung des Nettovermögens, z. B. '▲ +620,00 € (+16,0 %) seit gestern'."""
    if previous is None:
        return "Die Veränderung siehst du ab morgen."
    since = ("gestern" if (today - previous["day"]).days == 1
             else logic.format_day(previous["day"]))
    change = logic.net_worth_change(current, previous["value"])
    diff = change["diff"]
    if abs(diff) < 0.005:
        return f"● unverändert seit {since}"
    arrow, sign = ("▲", "+") if diff > 0 else ("▼", "−")
    text = f"{arrow} {sign}{logic.format_eur(abs(diff))}"
    if change["percent"] is not None:
        text += f" ({sign}{abs(change['percent']) * 100:.1f} %)".replace(".", ",")
    return f"{text} seit {since}"


def category_icon_html(icon, color):
    """Icon in einem Kästchen, das in der Kategoriefarbe eingefärbt ist."""
    return f'<span class="cat-icon" style="--c:{color}">{icon}</span>'


def entry_card_html(icon, color, name, category, amount_text, note=""):
    """Eine Karte für einen Eintrag der Vermögens- oder Schuldenliste.

    Farbe und Icon kommen immer aus derselben Quelle (logic.CATEGORIES und
    theme.CATEGORY_COLORS), damit eine Kategorie überall gleich aussieht.
    """
    # html.escape schützt davor, dass ein Name wie "<script>" als HTML ausgeführt wird.
    return (
        f'<div class="entry-card" style="--c:{color}">{category_icon_html(icon, color)}'
        f'<div class="entry-main"><div class="entry-name">{html.escape(name)}</div>'
        f'<span class="cat-pill">{category}</span></div>'
        f'<div class="entry-amount"><div class="entry-value">{amount_text}</div>'
        f'<div class="entry-note">{note}</div></div></div>'
    )


def goal_ring_html(progress, milestones):
    """Runder Fortschrittsring als SVG, mit Punkten für die Meilensteine.

    Trick: Der Ring ist ein Kreis mit gestrichelter Linie. stroke-dasharray ist der Umfang,
    stroke-dashoffset verschiebt den Strich so, dass nur der erreichte Anteil sichtbar ist.
    """
    radius = 84
    circumference = 2 * math.pi * radius
    offset = circumference * (1 - progress)
    # Bei 0 % keinen Strich zeichnen, sonst sieht man wegen der runden Enden einen Punkt.
    fill = "" if progress <= 0 else (
        f'<circle class="ring-fill" cx="100" cy="100" r="{radius}" stroke="url(#ringGradient)" '
        f'stroke-dasharray="{circumference:.2f}" stroke-dashoffset="{offset:.2f}" '
        f'style="--circ:{circumference:.2f}" transform="rotate(-90 100 100)"/>'
    )
    dots = []
    for milestone in milestones:
        # Position auf dem Kreis: oben starten (0 %), im Uhrzeigersinn
        angle = 2 * math.pi * milestone["percent"]
        x = 100 + radius * math.sin(angle)
        y = 100 - radius * math.cos(angle)
        state = "reached" if milestone["reached"] else "open"
        dots.append(f'<circle class="ring-dot {state}" cx="{x:.1f}" cy="{y:.1f}" r="8"/>')
    return (
        '<div class="goal-ring"><svg viewBox="0 0 200 200" role="img" '
        f'aria-label="{progress:.0%} des Sparziels erreicht">'
        '<defs><linearGradient id="ringGradient" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0" class="ring-stop-1"/><stop offset="1" class="ring-stop-2"/>'
        '</linearGradient></defs>'
        f'<circle class="ring-track" cx="100" cy="100" r="{radius}"/>{fill}{"".join(dots)}</svg>'
        f'<div class="ring-center"><div class="ring-percent">{progress:.0%}</div>'
        '<div class="ring-label">geschafft</div></div></div>'
    )


def milestones_html(milestones, current, target):
    """Liste der Meilensteine plus das Ziel selbst. Der nächste offene wird hervorgehoben."""
    rows = []
    steps = milestones + [{"percent": 1.0, "amount": target, "reached": current >= target}]
    next_found = False
    for step in steps:
        is_goal = step["percent"] == 1.0
        if step["reached"]:
            state, icon, note = "reached", "✅", "erreicht"
        else:
            state = "open" if next_found else "next"
            next_found = True
            icon = "🏆" if is_goal else "🏁"
            note = f"noch {logic.format_eur(step['amount'] - current)}"
        title = "Ziel" if is_goal else f"{step['percent']:.0%}"
        rows.append(
            f'<div class="milestone {state}"><span class="ms-icon">{icon}</span>'
            f'<div><div class="ms-title">{title} · {logic.format_eur(step["amount"])}</div>'
            f'<div class="ms-note">{note}</div></div></div>'
        )
    return f'<div class="milestones">{"".join(rows)}</div>'


def asset_form_fields(asset=None, categories=None, placeholder="z. B. Jordan 1 Chicago"):
    """Die Eingabefelder für einen Vermögenswert, gebraucht im Tab, im Onboarding und in den Dialogen.

    Mit `asset` sind die Felder vorausgefüllt (zum Bearbeiten). Mit `categories` stehen nur diese
    Kategorien zur Auswahl (z. B. im Kleiderschrank nur Kleidung und Sneaker).
    Muss innerhalb von st.form stehen.
    """
    categories = categories or list(logic.CATEGORIES)
    name = st.text_input("Name", value=asset["name"] if asset else "", placeholder=placeholder)
    category = st.selectbox(
        "Kategorie", categories, index=categories.index(asset["category"]) if asset else 0,
        format_func=lambda c: f"{logic.CATEGORIES[c]} {c}",
    )
    value = st.number_input("Aktueller Wert (€)", min_value=0.0, step=10.0, format="%.2f",
                            value=float(asset["value"]) if asset else 0.0)
    return name, category, value


def debt_form_fields(debt=None):
    """Die Eingabefelder für eine Schuld, gebraucht im Dialog zum Anlegen und zum Bearbeiten."""
    categories = list(logic.DEBT_CATEGORIES)
    name = st.text_input("Name", value=debt["name"] if debt else "", placeholder="z. B. Handy-Ratenkauf")
    category = st.selectbox(
        "Art", categories, index=categories.index(debt["category"]) if debt else 0,
        format_func=lambda c: f"{logic.DEBT_CATEGORIES[c]} {c}",
    )
    amount = st.number_input("Offener Betrag (€)", min_value=0.0, step=10.0, format="%.2f",
                             value=float(debt["amount"]) if debt else 0.0)
    return name, category, amount


def goal_form_fields(goal=None):
    """Die Eingabefelder für das Sparziel. Muss innerhalb von st.form stehen."""
    name = st.text_input("Wofür sparst du?", value=goal["name"] if goal else "",
                         placeholder="z. B. Erstes eigenes Auto")
    target = st.number_input("Zielbetrag (€)", min_value=1.0, step=100.0, format="%.2f",
                             value=float(goal["target"]) if goal else 10_000.0)
    monthly_rate = st.number_input("Monatliche Sparrate (€)", min_value=0.0, step=10.0, format="%.2f",
                                   value=float(goal["monthly_rate"]) if goal else 200.0)
    # Optional: Bis wann? Ein Schalter entscheidet, ob es ein Datum gibt. (Das Datumsfeld allein
    # könnte man nicht wieder leeren.) Im Formular startet der Schalter das Skript nicht neu,
    # deshalb ist das Datumsfeld immer sichtbar und zählt nur, wenn der Schalter an ist.
    # Frühestens nächster Monat; ein schon gespeichertes, älteres Datum bleibt wählbar,
    # sonst würde Streamlit einen Fehler melden. Vorschlag ohne Datum: in zwei Jahren.
    next_month = logic.month_start(today, 1)
    current = goal["deadline"] if goal else None
    use_deadline = st.toggle("Bis zu einem bestimmten Datum", value=current is not None,
                             help="Mit Datum rechnet die App aus, wie viel du pro Monat sparen musst.")
    deadline = st.date_input("Zieldatum", value=current or logic.month_start(today, 24),
                             format="DD.MM.YYYY", min_value=min(next_month, current or next_month))
    return name, target, monthly_rate, deadline if use_deadline else None


def save_new_asset(name, category, value):
    """Prüft die Eingabe und speichert. Gibt True zurück, wenn gespeichert wurde."""
    if not name.strip():
        st.error("Bitte gib einen Namen ein.")
        return False
    data.add_asset(name.strip(), category, value)
    # Den Toast merken wir uns in session_state, weil er beim Neustart (st.rerun) sonst verloren ginge.
    # XP gibt es nur für Geld, das man spart, nicht für gekaufte Dinge (siehe logic.savings_total)
    xp = " +XP" if category in logic.SAVING_CATEGORIES else ""
    st.session_state["flash"] = f"{logic.CATEGORIES[category]} {name.strip()} hinzugefügt!{xp}"
    return True


def save_goal_from_form(name, target, monthly_rate, deadline):
    """Prüft die Eingabe und speichert das Sparziel. Gibt True zurück, wenn gespeichert wurde."""
    if not name.strip():
        st.error("Bitte gib deinem Ziel einen Namen.")
        return False
    data.save_goal(name.strip(), target, monthly_rate, deadline)
    st.session_state["flash"] = "🎯 Sparziel gespeichert!"
    return True


def empty_state(icon, title, text, button_label=None, key=None):
    """Freundlicher Platzhalter statt einer leeren Tabelle oder eines leeren Diagramms.

    Mit button_label gibt es darunter einen Button; die Funktion gibt dann zurück, ob er geklickt wurde.
    """
    st.markdown(
        f'<div class="empty-state"><div class="empty-icon">{icon}</div>'
        f'<div class="empty-title">{title}</div><div class="empty-text">{text}</div></div>',
        unsafe_allow_html=True,
    )
    return bool(button_label) and st.button(button_label, key=key, type="primary", width="stretch")


def section_header(title, button_label=None, key=None):
    """Überschrift eines Tabs mit dem passenden Aktions-Button rechts daneben.

    So funktioniert jeder Tab gleich: Oben steht, worum es geht, und daneben der eine Button,
    der etwas Neues anlegt oder ändert. Das Formular öffnet sich erst dann als Dialog,
    statt dauerhaft Platz zu belegen. Gibt zurück, ob der Button geklickt wurde.
    """
    with st.container(horizontal=True, vertical_alignment="center", horizontal_alignment="distribute"):
        st.subheader(title, anchor=False, width="content")
        return bool(button_label) and st.button(button_label, key=key, type="primary")


@st.dialog("Vermögenswert hinzufügen")
def add_asset_dialog():
    with st.form("add_asset_dialog_form"):
        fields = asset_form_fields()
        submitted = st.form_submit_button("➕ Hinzufügen", type="primary", width="stretch")
    if submitted and save_new_asset(*fields):
        st.rerun()


@st.dialog("Dein Zimmer")
def room_dialog(room_key):
    """Öffnet sich, wenn man im Pixel-Zimmer ein Möbelstück anklickt: zeigt, was drin ist,
    und man kann direkt etwas Passendes hinzufügen."""
    room = logic.ROOMS[room_key]
    inside = [a for a in assets if a["category"] in room["categories"]]
    st.subheader(f"{room['emoji']} {room['name']}", anchor=False)
    kinds = " und ".join(room["categories"])
    if inside:
        st.caption(f"{kinds} · zusammen {logic.format_eur(sum(a['value'] for a in inside))}")
        for asset in inside:
            st.markdown(
                entry_card_html(logic.CATEGORIES[asset["category"]], theme.CATEGORY_COLORS[asset["category"]],
                                asset["name"], asset["category"], logic.format_eur(asset["value"])),
                unsafe_allow_html=True,
            )
        st.caption("Bearbeiten und löschen kannst du Einträge im Tab Vermögen.")
    else:
        st.caption(f"Hier ist noch nichts drin. Hier landen: {kinds}.")

    with st.form(f"room_form_{room_key}"):
        fields = asset_form_fields(categories=room["categories"], placeholder=room["example"])
        submitted = st.form_submit_button("➕ Hinzufügen", type="primary", width="stretch")
    if submitted and save_new_asset(*fields):
        st.rerun()


@st.dialog("Sparziel")
def goal_dialog(goal=None):
    """Neues Ziel setzen oder, mit `goal`, das bestehende ändern."""
    with st.form("goal_dialog_form"):
        fields = goal_form_fields(goal)
        submitted = st.form_submit_button("💾 Ziel speichern", type="primary", width="stretch")
    st.caption("Als gespart zählt dein Spargeld: Konten, Depot und Krypto minus Schulden. "
               "Sneaker, Sammlerstücke und Auto zählen nicht dazu.")
    if submitted and save_goal_from_form(*fields):
        st.rerun()  # ist das Ziel schon erreicht, feiert das Abzeichen „Ziel erreicht“


@st.dialog("Schuld eintragen")
def add_debt_dialog():
    with st.form("add_debt_dialog_form"):
        name, category, amount = debt_form_fields()
        submitted = st.form_submit_button("➕ Eintragen", type="primary", width="stretch")
    if submitted:
        if not name.strip():
            st.error("Bitte gib einen Namen ein.")
        else:
            data.add_debt(name.strip(), category, amount)
            st.session_state["flash"] = f"{logic.DEBT_CATEGORIES[category]} {name.strip()} erfasst"
            st.rerun()


@st.dialog("Schuld bearbeiten")
def edit_debt_dialog(debt):
    """Gleiches Muster wie bei den Vermögenswerten: vorausgefülltes Formular im Fenster."""
    with st.form(f"edit_debt_{debt['id']}"):
        name, category, amount = debt_form_fields(debt)
        saved = st.form_submit_button("💾 Speichern", type="primary", width="stretch")
    if saved:
        if not name.strip():
            st.error("Bitte gib einen Namen ein.")
        else:
            data.update_debt(debt["id"], name.strip(), category, amount)
            st.session_state["flash"] = f"{logic.DEBT_CATEGORIES[category]} {name.strip()} gespeichert"
            st.rerun()


@st.dialog("Vermögenswert bearbeiten")
def edit_asset_dialog(asset):
    """Fenster mit einem vorausgefüllten Formular. Speichern schließt es durch den Neustart."""
    with st.form(f"edit_asset_{asset['id']}"):
        new_name, new_category, new_value = asset_form_fields(asset)
        saved = st.form_submit_button("💾 Speichern", type="primary", width="stretch")
    if saved:
        if not new_name.strip():
            st.error("Bitte gib einen Namen ein.")
        else:
            data.update_asset(asset["id"], new_name.strip(), new_category, new_value)
            st.session_state["flash"] = f"{logic.CATEGORIES[new_category]} {new_name.strip()} gespeichert"
            st.rerun()


@st.dialog("Sparbuch")
def saving_dialog():
    """Eine Ein- oder Auszahlung erfassen. Optional wird sie gleich auf ein Konto gebucht."""
    accounts = {a["id"]: a for a in assets if a["category"] in logic.SAVING_CATEGORIES}
    with st.form("saving_form"):
        kind = st.radio("Was ist passiert?", ["💰 Eingezahlt", "💸 Entnommen"], horizontal=True)
        amount = st.number_input("Betrag (€)", min_value=0.0, step=10.0, format="%.2f")
        day = st.date_input("Datum", value=today, max_value=today, format="DD.MM.YYYY")
        note = st.text_input("Notiz (optional)", placeholder="z. B. Gehalt, Nebenjob, Geburtstag")
        account_id = st.selectbox(
            "Auch auf ein Konto buchen?", [None, *accounts],
            format_func=lambda i: "Nein, nur ins Sparbuch" if i is None
            else f"{logic.CATEGORIES[accounts[i]['category']]} {accounts[i]['name']}",
            help="Dann ändert sich der Wert dieses Eintrags im Vermögen gleich mit.",
        )
        submitted = st.form_submit_button("💾 Eintragen", type="primary", width="stretch")
    if not submitted:
        return
    signed = amount if kind.startswith("💰") else -amount
    if amount <= 0:
        st.error("Bitte gib einen Betrag über 0 ein.")
    elif account_id is not None and signed < 0 and amount > accounts[account_id]["value"]:
        st.error(f"Auf {accounts[account_id]['name']} sind nur "
                 f"{logic.format_eur(accounts[account_id]['value'])}.")
    else:
        data.add_saving(day, signed, note.strip(), account_id)
        # Hat dieser Eintrag etwas Besonderes geschafft? Dann gibt es eine eigene Meldung.
        new_savings = data.get_savings()
        new_streak = logic.saving_streak(new_savings, today)
        this_key = logic.month_key(today)
        net_before = logic.savings_by_month(savings).get(this_key, {"net": 0})["net"]
        net_after = logic.savings_by_month(new_savings).get(this_key, {"net": 0})["net"]
        rate = goal["monthly_rate"] if goal else 0
        if new_streak["months"] > streak["months"]:
            st.session_state["flash"] = f"🔥 Serie: {new_streak['months']} Monate in Folge gespart!"
        elif rate > 0 and net_before < rate <= net_after:
            st.session_state["flash"] = "🎉 Sparrate für diesen Monat geschafft!"
        elif signed > 0:
            st.session_state["flash"] = f"💰 {logic.format_eur(signed)} gespart! +XP"
        else:
            st.session_state["flash"] = f"💸 {logic.format_eur(amount)} entnommen"
        st.rerun()


@st.dialog("Deine Entscheidung")
def decide_wish_dialog(wish):
    """Kaufen oder verzichten. Auf Wunsch wird der Betrag gleich ins Sparbuch eingetragen."""
    st.markdown(f"**{html.escape(wish['name'])}** für **{logic.format_eur(wish['price'])}**")
    days_left = logic.wish_wait(wish, today)["days_left"]
    if days_left:
        st.caption(f"Deine Bedenkzeit läuft noch {days_left} Tage. Du kannst trotzdem schon entscheiden.")
    choice = st.radio("Wie entscheidest du dich?", ["💪 Ich verzichte", "🛍️ Ich kaufe es"], horizontal=True)
    skipped = choice.startswith("💪")
    accounts = {a["id"]: a for a in assets if a["category"] in logic.SAVING_CATEGORIES}
    # "nein": nichts eintragen, "buch": nur ins Sparbuch, sonst die id des Kontos
    booking = st.selectbox(
        "Betrag zur Seite gelegt?" if skipped else "Vom Ersparten bezahlt?", ["nein", "buch", *accounts],
        format_func=lambda i: "Nein, nichts eintragen" if i == "nein" else "Ja, nur ins Sparbuch" if i == "buch"
        else f"Ja, {'auf' if skipped else 'von'} {accounts[i]['name']}",
    )
    if not st.button("✅ So machen wir's", type="primary", width="stretch"):
        return
    account = accounts.get(booking)
    if not skipped and account and wish["price"] > account["value"]:
        st.error(f"Auf {account['name']} sind nur {logic.format_eur(account['value'])}.")
        return
    data.decide_wish(wish["id"], "skipped" if skipped else "bought", today, booking != "nein",
                     account["id"] if account else None)
    st.session_state["flash"] = (f"💪 {logic.format_eur(wish['price'])} nicht ausgegeben!" if skipped
                                 else f"🛍️ Viel Freude mit: {wish['name']}")
    st.rerun()


@st.dialog("Abo eintragen")
def add_subscription_dialog():
    with st.form("abo_form"):
        name = st.text_input("Welches Abo?", max_chars=60, placeholder="z. B. Streaming, Fitnessstudio")
        amount = st.number_input("Betrag (€)", min_value=0.01, max_value=100_000.0, value=None, step=1.0,
                                 format="%.2f", placeholder="z. B. 13,99")
        cycle = st.radio("Wie oft wird abgebucht?", list(logic.CYCLES), format_func=logic.CYCLES.get, horizontal=True)
        submitted = st.form_submit_button("➕ Hinzufügen", type="primary", width="stretch")
    if submitted:
        if not name.strip() or not amount:
            st.error("Bitte Name und Betrag angeben.")
            return
        data.add_subscription(name.strip(), amount, cycle)
        st.session_state["flash"] = f"{name.strip()} eingetragen"
        st.rerun()


@st.dialog("Abo gekündigt?")
def cancel_subscription_dialog(subscription):
    monthly = round(logic.monthly_cost(subscription), 2)
    st.write(f"**{subscription['name']}** kostet dich {logic.format_eur(monthly)} im Monat.")
    st.caption("Kündigen musst du beim Anbieter selbst. Hier hältst du fest, dass es erledigt ist.")
    raise_rate = goal is not None and st.toggle(
        f"Sparrate gleich um {logic.format_eur(monthly)} erhöhen", value=True, key="abo_raise_rate",
        help="Sonst verschwindet das Geld leicht im Alltag, statt gespart zu werden.")
    if st.button("✅ Ist gekündigt", type="primary", width="stretch", key="abo_confirm"):
        data.cancel_subscription(subscription["id"], today, monthly if raise_rate else 0)
        st.session_state["flash"] = f"{subscription['name']} gekündigt 💪"
        st.rerun()


def pet_condition(pet):
    """Wofür es ein Haustier gibt, als Text."""
    return ("den ersten Monat, in dem du etwas sparst" if pet["months"] == 1
            else f"{pet['months']} Monate in Folge gespart")


@st.dialog("Deine Figur")
def figure_dialog():
    """Aussehen und Haustier wählen. Die Vorschau zeigt jede Änderung sofort, gespeichert wird erst am Ende."""
    preview = st.container()

    def pick(label, field, options, format_func):
        # Ein Klick auf die aktive Auswahl hebt sie auf (None): Dann bleibt es beim alten Wert.
        chosen = st.pills(label, list(options), default=figure[field], format_func=format_func, key=f"figure_{field}")
        return chosen or figure[field]

    draft = {
        "name": st.text_input("Name", value=figure["name"], max_chars=character.NAME_MAX,
                              placeholder="z. B. Alex", key="figure_name").strip(),
        "skin": pick("Haut", "skin", character.SKINS, lambda k: character.SKINS[k][0]),
        "hair": pick("Frisur", "hair", character.HAIRS, character.HAIRS.get),
    }
    if draft["hair"] == "glatze":
        draft["hair_color"] = figure["hair_color"]
    else:
        draft["hair_color"] = pick("Haarfarbe", "hair_color", character.HAIR_COLORS,
                                   lambda k: character.HAIR_COLORS[k][0])
    draft["shirt"] = pick("Shirt", "shirt", character.SHIRTS, lambda k: character.SHIRTS[k][0])
    draft["extra"] = pick("Extra", "extra", character.EXTRAS, character.EXTRAS.get)

    all_pets = logic.pets(savings)
    own = {pet["key"]: f"{pet['emoji']} {pet['name']}" for pet in all_pets if pet["unlocked"]}
    if own:
        draft["pet"] = pick("Haustier", "pet", ["keins", *own], lambda k: own.get(k, "Keins"))
    else:
        draft["pet"] = "keins"
    locked = [f"🔒 {pet['emoji']} {pet['name']}: {pet_condition(pet)}" for pet in all_pets if not pet["unlocked"]]
    if locked:
        st.caption("Haustiere kann man nicht kaufen, nur ersparen.  \n" + "  \n".join(locked))

    preview.markdown(character.preview_svg(draft, level["number"]), unsafe_allow_html=True)
    if st.button("Speichern", type="primary", width="stretch", key="save_figure"):
        # Wer das neueste Tier behält, bekommt auch das nächste automatisch ("auto").
        if not own or draft["pet"] == list(own)[-1]:
            draft["pet"] = "auto"
        data.set_setting("figure", draft)
        st.session_state["flash"] = "Deine Figur ist fertig 🎨"
        st.rerun()


def recap_slides(recap):
    """Die Seiten des Rückblicks als HTML. Die letzte Seite, die Karte, kommt im Dialog dazu."""
    def slide(icon, small, big, text, extra=""):
        return (f'<div class="recap-slide"><div class="recap-icon">{icon}</div><div class="recap-small">{small}</div>'
                f'<div class="recap-big">{big}</div>{extra}<div class="recap-text">{text}</div></div>')

    name = html.escape(figure["name"])
    count = len(recap["months"])
    running = recap["year"] == today.year and today.month < 12
    slides = [slide(character.preview_svg(figure, level["number"]), f"Dein Sparjahr {recap['year']}",
                    f"Hi {name}!" if name else "Dein Jahr!",
                    "So lief es bis jetzt." if running else "Zeit für einen Blick zurück.")]

    if recap["saved"] > 0:
        slides.append(slide("🐷", "Du hast gespart", logic.format_eur(recap["saved"], 0),
                            f"In <b>{recap['months_plus']} von {count}</b> Monaten blieb etwas übrig."))
    else:
        slides.append(slide("🧾", "Unterm Strich", logic.format_eur(recap["saved"], 0),
                            f"Es ging mehr raus als rein. Eingezahlt hast du trotzdem "
                            f"<b>{logic.format_eur(recap['paid_in'], 0)}</b>."))

    if recap["months_plus"]:
        best_key, best_net = recap["best"]
        bars = "".join(
            f'<div class="recap-bar{" best" if key == best_key else ""}">'
            f'<span style="height:{max(net, 0) / best_net * 100:.0f}px"></span>{logic.month_label(key, short=True)[0]}</div>'
            for key, net in recap["months"])
        run = recap["longest"]
        slides.append(slide("🏆", "Dein bester Monat", logic.month_label(best_key).split()[0],
                            f"<b>{logic.format_eur(best_net, 0)}</b> gespart. "
                            + (f"Längste Serie: <b>{run} Monate</b> am Stück." if run > 1 else ""),
                            f'<div class="recap-bars">{bars}</div>'))

    if recap["thoughtful"] or recap["skipped"]:
        number = recap["thoughtful"]
        slides.append(slide("🧘", "Erst nachgedacht", f"{number} {'Wunsch' if number == 1 else 'Wünsche'}",
                            "30 Tage überdacht, dann entschieden."
                            + (f" Nicht ausgegeben: <b>{logic.format_eur(recap['skipped_total'], 0)}</b>."
                               if recap["skipped"] else "")))

    emoji, type_name, type_text = logic.SAVER_TYPES[recap["type"]]
    slides.append(slide(emoji, "Dein Spartyp", type_name, type_text))
    return slides


def recap_step(change):
    st.session_state["recap_slide"] = st.session_state.get("recap_slide", 0) + change


def recap_restart():
    """Beim Schließen: Das nächste Öffnen beginnt wieder auf der ersten Seite."""
    st.session_state["recap_slide"] = 0


@st.dialog("🎁 Jahresrückblick", on_dismiss=recap_restart)
def recap_dialog():
    recap = logic.year_recap(recap_year, today, savings, wishes)
    slides = recap_slides(recap)
    last = len(slides)  # die Karte kommt nach allen Seiten
    current = min(st.session_state.get("recap_slide", 0), last)
    dots = "".join(f'<span class="{"on" if index <= current else ""}"></span>' for index in range(last + 1))
    st.markdown(f'<div class="recap-dots" role="img" aria-label="Seite {current + 1} von {last + 1}">{dots}</div>',
                unsafe_allow_html=True)

    if current < last:
        st.markdown(slides[current], unsafe_allow_html=True)
    else:
        show_amounts = st.toggle("Beträge und Level zeigen", key="recap_amounts")
        recap_card.recap_card(recap, figure, level, show_amounts)
        st.caption("Das Bild entsteht in deinem Browser, hochgeladen wird nichts. Ohne den Schalter "
                   "verrät die Karte nicht, wie viel Geld du hast.")

    with st.container(horizontal=True, horizontal_alignment="distribute"):
        st.button("← Zurück", key="recap_back", on_click=recap_step, args=(-1,), disabled=current == 0)
        if current < last:
            st.button("Weiter →", key="recap_next", type="primary", on_click=recap_step, args=(1,))
        elif st.button("Fertig", key="recap_done"):
            recap_restart()  # nicht als on_click: Das liefe vorher, und dieser Zweig wäre dann schon weg
            st.rerun()


@st.dialog("Wirklich löschen?")
def confirm_delete_dialog(label, delete_function, entry_id):
    """Fragt einmal nach, bevor ein Eintrag endgültig gelöscht wird."""
    st.write(f"**{label}** wird endgültig gelöscht.")
    cancel, confirm = st.columns(2)
    if cancel.button("Abbrechen", width="stretch"):
        st.rerun()
    if confirm.button("🗑️ Löschen", type="primary", width="stretch"):
        delete_function(entry_id)
        st.session_state["flash"] = f"{label} gelöscht"
        st.rerun()


# ---------------------------------------------------------------------------
# Seitenleiste: Demo-Modus
# Im Demo-Modus arbeitet die App mit demo.db statt mit finanzen.data.
# Die echten Daten werden dabei weder gelesen noch verändert.
# ---------------------------------------------------------------------------
def forget_inputs():
    """Regler und Felder (Zeitreise, Kauf-Check, Figur, Rückblick) zurücksetzen. Sonst würden ihre alten
    Werte nach dem Wechsel zwischen Demo und echten Daten in der anderen Datenbank landen."""
    for key in list(st.session_state):
        if str(key).startswith(("future_", "wish_", "hourly_wage", "figure_", "recap_", "abo_")):
            del st.session_state[key]


def switch_demo_mode():
    """Läuft beim Umlegen des Schalters, noch bevor das Skript neu startet."""
    if st.session_state["demo_mode"]:
        demo.build_demo_database()  # jedes Einschalten startet mit frischen Beispieldaten
        st.session_state["flash"] = "🎬 Demo-Modus an: Beispieldaten geladen"
    else:
        st.session_state["flash"] = "Demo-Modus aus: wieder deine echten Daten"
    forget_inputs()
    # Der Chat bezog sich auf die anderen Daten, also leeren. Ein offenes Onboarding endet.
    st.session_state["chat_api_history"] = []
    st.session_state["chat_display"] = []
    st.session_state.pop("onboarding_step", None)


def start_demo():
    """Der Demo-Button in der Begrüßung legt einfach den Schalter in der Seitenleiste um."""
    st.session_state["demo_mode"] = True
    switch_demo_mode()


with st.sidebar:
    st.markdown("### ⚙️ Einstellungen")
    st.toggle("🎬 Demo-Modus", key="demo_mode", on_change=switch_demo_mode,
              help="Lädt Beispieldaten zum Vorführen. Deine echten Daten bleiben unverändert.")
    demo_mode = st.session_state["demo_mode"]
    if demo_mode:
        st.caption("Du siehst Beispieldaten. Deine echten Daten bleiben unberührt. "
                   "Probier ruhig alles aus, auch Löschen.")
        if st.button("↺ Demo zurücksetzen", width="stretch"):
            demo.build_demo_database()
            forget_inputs()
            st.session_state["flash"] = "Beispieldaten zurückgesetzt"
            st.rerun()
    else:
        st.caption("Zum Vorführen: lädt realistische Beispieldaten mit Kredit, Sparziel "
                   "und freigeschalteten Abzeichen.")

    # Hell/Dunkel: Streamlit erlaubt keinen Wechsel aus Python heraus, nur über sein Menü.
    st.markdown("### 🌗 Darstellung")
    st.caption(f"Gerade: **{'Hell' if theme_mode == 'light' else 'Dunkel'}**. Umschalten im Menü "
               "**⋮** oben rechts: Light, Dark oder System (wie dein Gerät).")

if demo_mode and not demo.DEMO_DB_PATH.exists():
    demo.build_demo_database()
# Ab hier spricht die App nur noch über `data` mit der Datenbank. Das Objekt ist fest an eine
# Datei gebunden. Auch Dialoge, die Streamlit später einzeln neu ausführt, benutzen das Objekt
# aus dem Durchlauf, in dem sie geöffnet wurden, und treffen deshalb immer die richtige Datei.
data = db.Database(demo.DEMO_DB_PATH if demo_mode else db.DB_PATH)

# ---------------------------------------------------------------------------
# Daten laden
# ---------------------------------------------------------------------------
data.init_db()
assets = data.get_assets()
debts = data.get_debts()
goal = data.get_goal()
assets_total = logic.total_assets(assets)  # nur Vermögenswerte, für Diagramm und Anteile
debts_total = logic.total_debts(debts)
total = logic.net_worth(assets, debts)     # Vermögen minus Schulden
saved = logic.savings_total(assets, debts)  # nur Konten, Depot, Krypto minus Schulden: für Level und Sparziel
level = logic.get_level(saved)
today = date.today()
savings = data.get_savings()                     # Sparbuch: Ein- und Auszahlungen
streak = logic.saving_streak(savings, today)     # Monate in Folge gespart
wishes = data.get_wishes()                       # Wunschliste mit Bedenkzeit
badges = logic.get_badges(assets, debts, goal, streak["months"], savings, wishes)
# Annahmen für die Zeitreise (Rendite, Inflation ...) und der Stundenlohn für den Kauf-Check
assumptions = {**logic.DEFAULT_ASSUMPTIONS, **data.get_setting("assumptions", {})}
hourly_wage = data.get_setting("hourly_wage", 0)
figure = character.resolve(data.get_setting("figure"), savings)  # Aussehen und Haustier
subscriptions = data.get_subscriptions()          # laufende und gekündigte Abos
recap_year = logic.recap_year(today, savings)    # Jahr für den Rückblick, None ohne Einträge

# Verlauf: heutigen Stand festhalten (ein Wert pro Tag) und den letzten Stand davor holen.
if assets or debts:
    data.save_snapshot(today, total)
previous_snapshot = data.get_last_snapshot_before(today)

# Meldung aus dem vorherigen Durchlauf anzeigen (siehe "flash" weiter unten)
if "flash" in st.session_state:
    st.toast(st.session_state.pop("flash"))

# ---------------------------------------------------------------------------
# Seitenleiste: Datensicherung. Steht vor dem Onboarding, damit man auf einem neuen Rechner
# gleich die alten Daten einspielen kann. Im Demo-Modus gibt es nichts zu sichern.
# ---------------------------------------------------------------------------
@st.dialog("💾 Sicherung einspielen")
def restore_dialog():
    st.caption("Wähl eine Datei, die du hier vorher gespeichert hast. Sie wird erst geprüft.")
    upload = st.file_uploader("Sicherungsdatei", type="json", key="restore_file",
                              max_upload_size=backup.MAX_BYTES // 1_000_000)
    if not upload:
        return
    try:
        content = backup.parse(upload.getvalue())
    except backup.BackupError as error:
        st.error(f"{error} Es wurde nichts verändert.")
        return
    counts = {name: len(content["tables"].get(table, [])) for table, name in [
        ("assets", "Vermögenswerte"), ("debts", "Schulden"), ("savings", "Sparbuch-Einträge"),
        ("wishes", "Wünsche"), ("subscriptions", "Abos")]}
    st.markdown(f"**Stand vom {logic.format_day(content['created'])}**  \n"
                + " · ".join(f"{count} {name}" for name, count in counts.items()))
    st.warning("Das ersetzt alle Daten, die jetzt in der App stehen. Der jetzige Stand wird vorher "
               "als eigene Datei im Datenordner aufgehoben.")
    if st.button("Daten ersetzen", type="primary", width="stretch", key="restore_confirm"):
        old = backup.restore(data.path, content["tables"])
        forget_inputs()
        st.session_state.pop("onboarding_step", None)
        st.session_state["flash"] = f"Sicherung eingespielt. Der alte Stand liegt in {old.name}"
        st.rerun()


if not demo_mode:
    with st.sidebar:
        st.markdown("### 💾 Datensicherung")
        last_backup = data.get_setting("last_backup")
        st.caption("Deine Daten liegen nur auf diesem Rechner. "
                   + (f"Letzte Sicherung: {logic.format_day(date.fromisoformat(last_backup))}." if last_backup
                      else "Du hast noch keine Sicherung."))
        st.download_button("⬇️ Sicherung speichern", backup.export_json(data.path, today), key="save_backup",
                           file_name=f"levelup-sicherung-{today.isoformat()}.json", mime="application/json",
                           width="stretch", on_click=data.set_setting, args=("last_backup", today.isoformat()),
                           help="Die Datei ist nicht verschlüsselt. Leg sie nur dort ab, wo sie sonst niemand liest.")
        if st.button("⬆️ Sicherung einspielen", key="open_restore", width="stretch"):
            restore_dialog()

# ---------------------------------------------------------------------------
# Onboarding für neue Nutzer: Willkommen -> erster Vermögenswert -> Sparziel.
# Der aktuelle Schritt steht in session_state. Solange das Onboarding läuft,
# beendet st.stop() das Skript, bevor Tabs und Feier-Logik kommen.
# ---------------------------------------------------------------------------
ONBOARDING_STEPS = ["Willkommen", "Vermögen", "Sparziel"]


def onboarding_steps_html(current):
    """Fortschrittsanzeige oben: erledigte Schritte mit Haken, der aktuelle hervorgehoben."""
    items = []
    for number, label in enumerate(ONBOARDING_STEPS, start=1):
        state = "done" if number < current else "current" if number == current else "open"
        mark = "✓" if number < current else number
        items.append(f'<div class="ob-step {state}"><span class="ob-dot">{mark}</span>{label}</div>')
    return (f'<div class="ob-steps">{"".join(items)}</div>'
            f'<div class="ob-count">Schritt {current} von {len(ONBOARDING_STEPS)}</div>')


def onboarding_intro_html(icon, title, text):
    return (f'<div class="ob-intro"><div class="ob-icon">{icon}</div>'
            f'<div class="ob-title">{title}</div><div class="ob-text">{text}</div></div>')


def go_to_step(number):
    st.session_state["onboarding_step"] = number
    st.rerun()


def finish_onboarding():
    """Merkt sich in der Datenbank, dass das Onboarding erledigt ist, und öffnet das Dashboard."""
    data.set_setting("onboarding_done", True)
    # Ausgangsstand für die Feier setzen: Was im Onboarding freigeschaltet wurde
    # (z. B. "Erster Schritt"), wird gleich danach auf dem Dashboard gefeiert.
    if data.get_setting("achievements_seen") is None:
        data.set_setting("achievements_seen", {"level": 1, "badges": [], "pets": []})
    st.session_state.pop("onboarding_step", None)
    st.rerun()


if "onboarding_step" in st.session_state or logic.needs_onboarding(
        assets, debts, goal, data.get_setting("onboarding_done", False)):
    step = st.session_state.setdefault("onboarding_step", 1)
    with st.container(key="onboarding"):
        st.markdown(onboarding_steps_html(step), unsafe_allow_html=True)

        if step == 1:
            st.markdown(
                onboarding_intro_html(
                    "🚀", "Willkommen bei LevelUp Finanzen!",
                    "Behalte dein ganzes Vermögen im Blick, vom Girokonto bis zu den Sneakern, "
                    "und steig dabei Level für Level auf.")
                + '<div class="ob-features">'
                  '<div>💰 <b>Vermögen erfassen</b> und sehen, wie es sich verteilt</div>'
                  '<div>🎯 <b>Sparziel setzen</b> und wissen, wann du es erreichst</div>'
                  '<div>🏅 <b>Level und Abzeichen</b> für jeden Fortschritt sammeln</div>'
                  '</div>'
                  '<div class="ob-note">🔒 Deine Daten bleiben lokal auf deinem Rechner.</div>',
                unsafe_allow_html=True,
            )
            if st.button("Los geht's →", type="primary", width="stretch"):
                go_to_step(2)
            if not demo_mode:
                st.button("🎬 Erst mal mit Beispieldaten ansehen", width="stretch", on_click=start_demo)
            if st.button("Überspringen", type="tertiary", width="stretch"):
                finish_onboarding()

        elif step == 2:
            st.markdown(onboarding_intro_html(
                "💰", "Dein erster Vermögenswert",
                "Zum Beispiel dein Girokonto, ein ETF-Depot oder deine liebsten Sneaker. "
                "Weitere kannst du später jederzeit hinzufügen."), unsafe_allow_html=True)
            with st.form("onboarding_asset"):
                fields = asset_form_fields()
                submitted = st.form_submit_button("Speichern und weiter →", type="primary", width="stretch")
            if submitted and save_new_asset(*fields):
                go_to_step(3)
            if st.button("Später", type="tertiary", width="stretch"):
                go_to_step(3)

        else:
            st.markdown(onboarding_intro_html(
                "🎯", "Dein Sparziel",
                "Wofür sparst du gerade? Die App rechnet dir aus, wann du es mit deiner "
                "Sparrate erreichst."), unsafe_allow_html=True)
            with st.form("onboarding_goal"):
                fields = goal_form_fields()
                submitted = st.form_submit_button("Ziel speichern und loslegen 🎉", type="primary",
                                                  width="stretch")
            if submitted and save_goal_from_form(*fields):
                finish_onboarding()
            if st.button("Später", type="tertiary", width="stretch"):
                finish_onboarding()
    st.stop()

# ---------------------------------------------------------------------------
# Neue Erfolge erkennen und feiern
# In der Datenbank steht, welches Level und welche Abzeichen schon gefeiert wurden.
# Was neu dazukommt, wird genau einmal gefeiert und dann gespeichert.
# ---------------------------------------------------------------------------
unlocked_keys = [b["key"] for b in badges if b["unlocked"]]
stored = data.get_setting("achievements_seen")
seen = {"level": stored["level"], "badges": set(stored["badges"])} if stored else None
new_achievements = logic.find_new_achievements(level["number"], unlocked_keys, seen)

# Haustiere genauso. Fehlt der Eintrag (Stand vor dem Update), gelten sie als schon gefeiert.
unlocked_pets = [pet for pet in logic.pets(savings) if pet["unlocked"]]
seen_pets = stored.get("pets") if stored else None
new_pets = [pet for pet in unlocked_pets if seen_pets is not None and pet["key"] not in seen_pets]

if seen is None or seen_pets is None or new_pets or new_achievements["level"] or new_achievements["badges"]:
    data.set_setting("achievements_seen", {
        "level": max(level["number"], seen["level"] if seen else 0),
        "badges": sorted(set(unlocked_keys) | (seen["badges"] if seen else set())),
        "pets": sorted({pet["key"] for pet in unlocked_pets} | set(seen_pets or [])),
    })

celebration_lines = []
if new_achievements["level"]:
    celebration_lines.append(f"Level {level['number']} erreicht: {level['emoji']} {level['name']}!")
    # Was dabei neu ins Zimmer kommt (vom zuletzt gefeierten Level bis jetzt)
    for _, emoji, name in logic.new_room_upgrades(seen["level"] if seen else 1, level["number"]):
        celebration_lines.append(f"Neu in deinem Zimmer: {emoji} {name}")
for badge in badges:
    if badge["key"] in new_achievements["badges"]:
        celebration_lines.append(f"Neues Abzeichen: {badge['emoji']} {badge['title']}")
for pet in new_pets:
    celebration_lines.append(f"Neues Haustier: {pet['emoji']} {pet['name']}!")
if celebration_lines:
    st.balloons()
    for line in celebration_lines:
        st.toast(f"🎉 {line}")

# ---------------------------------------------------------------------------
# Kopfzeile: Name der App, Level und Abzeichen
# ---------------------------------------------------------------------------
unlocked = len(unlocked_keys)
ready_wishes = sum(w["status"] == "open" and logic.wish_wait(w, today)["days_left"] == 0 for w in wishes)
st.markdown(
    f'<div class="topbar"><span class="brand">🚀 LevelUp Finanzen</span>'
    f'<span class="chips"><span class="chip">{level["emoji"]} Level {level["number"]} · {level["name"]}</span>'
    f'<span class="chip">🏅 {unlocked} / {len(badges)} Abzeichen</span>'
    + (f'<span class="chip">🔥 {streak["months"]} Mon. Serie</span>' if streak["months"] else "")
    + (f'<span class="chip">🔔 {ready_wishes} {"Wunsch" if ready_wishes == 1 else "Wünsche"} zu entscheiden</span>'
       if ready_wishes else "")
    + ('<span class="chip demo">🎬 Demo-Daten</span>' if demo_mode else "")
    + '</span></div>',
    unsafe_allow_html=True,
)

tab_home, tab_savings, tab_assets, tab_debts, tab_goal, tab_wishes, tab_future, tab_chat = st.tabs(
    ["🏠 Übersicht", "🐷 Sparen", "💰 Vermögen", "💳 Schulden", "🎯 Sparziel", "🛒 Wünsche", "🔮 Zukunft",
     "✨ Assistent"]
)

# ---------------------------------------------------------------------------
# Tab: Übersicht (Startseite als Dashboard)
# ---------------------------------------------------------------------------
with tab_home:
    # Feier-Banner, nur in dem Durchlauf, in dem etwas Neues erreicht wurde
    if celebration_lines:
        st.markdown(
            '<div class="celebrate-banner"><span class="celebrate-icon">🎉</span><div>'
            + "".join(f"<div>{line}</div>" for line in celebration_lines)
            + "</div></div>",
            unsafe_allow_html=True,
        )

    # Große Kennzahl oben
    breakdown = (f"{logic.format_eur(assets_total)} Vermögen − {logic.format_eur(debts_total)} Schulden"
                 if debts else "keine Schulden erfasst")
    change = (change_text(total, previous_snapshot, today) if (assets or debts)
              else "Leg los, indem du dein Vermögen erfasst.")
    st.markdown(
        f'<div class="hero"><div>'
        f'<div class="hero-label">Nettovermögen</div>'
        f'<div class="hero-value">{logic.format_eur(total)}</div>'
        f'<div class="hero-change">{change}</div>'
        f'<div class="hero-sub">{breakdown}</div></div>'
        + (f'<div class="hero-saved">🐷 Davon Spargeld<b>{logic.format_eur(saved)}</b>'
           'zählt für Level und Sparziel</div>' if assets or debts else "")
        + '</div>',
        unsafe_allow_html=True,
    )

    # Hinweis mit Button, solange noch etwas Wichtiges fehlt
    if not assets and not debts:
        if empty_state("🌱", "Noch keine Einträge",
                       "Leg deinen ersten Vermögenswert an, dann füllt sich dein Dashboard.",
                       "➕ Ersten Vermögenswert anlegen", key="empty_home_asset"):
            add_asset_dialog()
    elif not goal:
        if empty_state("🎯", "Noch kein Sparziel",
                       "Mit einem Ziel siehst du, wann du es bei deiner Sparrate erreichst.",
                       "🎯 Sparziel setzen", key="empty_home_goal"):
            goal_dialog()

    # Rund um den Jahreswechsel: Hinweis auf den Jahresrückblick (sonst im Tab Sparen)
    if recap_year and today.month in (12, 1):
        with st.container(horizontal=True, vertical_alignment="center", key="recap_teaser"):
            st.markdown(f"🎁 **Dein Sparjahr {recap_year} ist da.** Schau, was du geschafft hast.")
            if st.button("Ansehen", key="open_recap_home", type="primary"):
                recap_dialog()

    # --- Pixel-Zimmer: dein Vermögen als Möbel (Idee aus dem ursprünglichen Konzept) ---
    with st.container(horizontal=True, vertical_alignment="center", horizontal_alignment="distribute"):
        st.markdown("#### 🏠 Dein Zimmer", width="content")
        if st.button("🎨 Figur gestalten", key="edit_figure"):
            figure_dialog()
    clicked_room = home_scene.home_scene(assets, theme_mode, level["number"], figure)
    if clicked_room:
        room_dialog(clicked_room)
    # Das Zimmer wächst mit dem Level: Was kommt als Nächstes dazu?
    upgrades = logic.room_upgrades(level["number"])
    if upgrades["next"]:
        next_level, next_emoji, next_name = upgrades["next"]
        missing = logic.LEVELS[next_level - 1][0] - saved  # Schwelle des Levels minus Spargeld
        st.caption(f"🔓 Level {next_level} bringt neu ins Zimmer: {next_emoji} **{next_name}** "
                   f"(noch {logic.format_eur(missing)})")
    else:
        st.caption("👑 Dein Zimmer ist komplett eingerichtet. Alles freigeschaltet!")
    next_pet = next((pet for pet in logic.pets(savings) if not pet["unlocked"]), None)
    if next_pet:
        st.caption(f"🐾 Nächstes Haustier: {next_pet['emoji']} **{next_pet['name']}** "
                   f"für {pet_condition(next_pet)}")

    # Vier Karten darunter
    category_count = len(logic.totals_by_category(assets))
    asset_info = (f"{len(assets)} Einträge in {category_count} Kategorien" if assets
                  else "Noch keine Einträge")
    if not debts:
        debt_info = "Schuldenfrei 💪"
    else:
        debt_info = "1 offener Posten" if len(debts) == 1 else f"{len(debts)} offene Posten"

    if goal:
        goal_progress = logic.goal_progress(saved, goal["target"])
        goal_months = logic.months_to_goal(saved, goal["target"], goal["monthly_rate"])
        if goal_months == 0:
            goal_info = f"{html.escape(goal['name'])}: geschafft! 🏆"
        elif goal_months is None:
            goal_info = f"{html.escape(goal['name'])}: mit 0 € Sparrate nicht erreichbar"
        else:
            goal_info = f"{html.escape(goal['name'])}: noch {goal_months} Monate"
        # Mit Zieldatum: dazu, ob man im Plan liegt
        if goal["deadline"] and goal_months != 0:
            plan = logic.goal_plan(saved, goal["target"], goal["monthly_rate"], goal["deadline"], today)
            if plan["on_track"]:
                goal_info += " · auf Kurs ✓"
            elif plan["needed_rate"] is not None:
                goal_info += f" · nötig: {logic.format_eur(plan['needed_rate'])}/Monat"
        goal_card = stat_card_html("🎯", "Sparziel", f"{goal_progress:.0%}", goal_info, "primary",
                                   bar_html(goal_progress))
    else:
        goal_card = stat_card_html("🎯", "Sparziel", "–", "Noch kein Sparziel gesetzt", "primary")

    if level["next_threshold"] is None:
        level_info = f"{level['name']} · höchstes Level erreicht"
    else:
        level_info = f"{level['name']} · nächstes: {level['next_emoji']} {level['next_name']}"

    cards = [
        stat_card_html("💰", "Vermögen", logic.format_eur(assets_total), asset_info, "success"),
        stat_card_html("💳", "Schulden",
                       f"− {logic.format_eur(debts_total)}" if debts else logic.format_eur(0),
                       debt_info, "danger"),
        goal_card,
        stat_card_html(level["emoji"], "Level", f"Level {level['number']}", level_info, "warning",
                       bar_html(level["progress"])),
    ]
    # Ein CSS-Raster ordnet die Karten je nach Bildschirmbreite in 4, 2 oder 1 Spalte an.
    st.markdown(f'<div class="stat-wrap"><div class="stat-grid">{"".join(cards)}</div></div>', unsafe_allow_html=True)

    # --- Verlauf des Nettovermögens ------------------------------------------------
    # Die App speichert jeden Tag, an dem sie geöffnet wird, einen Wert (siehe save_snapshot oben).
    with st.container(horizontal=True, vertical_alignment="center", horizontal_alignment="distribute"):
        st.markdown("#### 📈 Dein Verlauf", width="content")
        range_label = st.segmented_control("Zeitraum", list(logic.HISTORY_RANGES), default="6 Monate",
                                           key="history_range", label_visibility="collapsed")
    # Klickt man den gewählten Zeitraum noch einmal an, ist nichts gewählt: dann den Standard nehmen.
    range_label = range_label or "6 Monate"
    points = logic.history_in_range(data.get_history(), today, logic.HISTORY_RANGES[range_label])
    summary = logic.history_summary(points)
    if summary is None:
        st.caption("Dein Verlauf wächst mit jedem Tag, an dem du die App öffnest. "
                   "Ab dem zweiten Tag siehst du hier eine Kurve.")
    else:
        diff, percent = summary["change"]["diff"], summary["change"]["percent"]
        arrow, sign = ("▲", "+") if diff >= 0 else ("▼", "−")
        change_label = f"{arrow} {sign}{logic.format_eur(abs(diff))}"
        if percent is not None:
            change_label += f" ({sign}{abs(percent) * 100:.1f} %)".replace(".", ",")
        high = summary["high"]
        st.caption(f"**{change_label}** in {summary['days']} Tagen · Rekord: "
                   f"**{logic.format_eur(high['value'])}** am {logic.format_day(high['day'])}")

        days = [p["day"] for p in points]
        values = [p["value"] for p in points]
        fig = go.Figure([
            go.Scatter(x=days, y=values, mode="lines+markers" if len(points) <= 40 else "lines",
                       line=dict(color=palette["primary"], width=3, shape="spline", smoothing=0.4),
                       marker=dict(size=6), name="Nettovermögen",
                       hovertemplate="%{x|%d.%m.%Y}: %{y:,.2f} €<extra></extra>"),
            # Der Rekord bekommt einen eigenen Punkt
            go.Scatter(x=[high["day"]], y=[high["value"]], mode="markers", name="Rekord",
                       marker=dict(size=13, symbol="star", color=palette["warning"],
                                   line=dict(color=palette["bg"], width=1)),
                       hovertemplate="Rekord am %{x|%d.%m.%Y}: %{y:,.2f} €<extra></extra>"),
        ])
        fig.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color=palette["text"], family=theme.FONT_FAMILY),
            margin=dict(t=10, b=10, l=10, r=10), height=280, showlegend=False,
            xaxis=dict(tickformat="%d.%m.", gridcolor=palette["border"]),
            # ",.0f": ganze Euro mit Tausenderpunkt (21.000 €) statt Plotlys englischem "21k"
            yaxis=dict(gridcolor=palette["border"], ticksuffix=" €", tickformat=",.0f"),
            separators=",.",  # deutsches Zahlenformat
        )
        st.plotly_chart(fig, width="stretch", config=CHART_CONFIG)

    # --- XP-Leiste bis zum nächsten Level ---------------------------------------
    st.markdown("#### ⭐ Dein Level")
    if level["next_threshold"] is None:
        xp_next = "Höchstes Level erreicht 🚀"
        xp_scale = f"<span>{logic.format_eur(saved)}</span>"
    else:
        xp_next = (f"noch <b>{logic.format_eur(level['next_threshold'] - saved)}</b> bis Level "
                   f"{level['number'] + 1} {level['next_emoji']} {level['next_name']}")
        xp_scale = (f"<span>{logic.format_eur(level['threshold'])}</span>"
                    f"<span>{logic.format_eur(level['next_threshold'])}</span>")

    # Alle Level als Stufen: erreicht, aktuell, noch offen
    steps = []
    for number, (threshold, name, emoji) in enumerate(logic.LEVELS, start=1):
        state = "reached" if number < level["number"] else "current" if number == level["number"] else "open"
        short = f"{threshold // 1000}k €" if threshold >= 1000 else "0 €"
        steps.append(f'<div class="step {state}" title="{name} ab {logic.format_eur(threshold)}">'
                     f'<span class="step-icon">{emoji}</span><span class="step-label">Lv {number}</span>'
                     f'<span class="step-min">{short}</span></div>')

    st.markdown(
        f'<div class="xp-panel">'
        f'<div class="xp-head"><span class="xp-level">{level["emoji"]} Level {level["number"]} · {level["name"]}</span>'
        f'<span class="xp-next">{xp_next}</span></div>'
        f'<div class="xp-bar"><div style="width:{level["progress"] * 100:.1f}%"></div></div>'
        f'<div class="xp-scale">{xp_scale}</div>'
        f'<div class="xp-note">Es zählt dein Spargeld: <b>{logic.format_eur(saved)}</b> auf Konten, im Depot '
        'und in Krypto, minus Schulden. Sneaker, Sammlerstücke und Auto bringen keine XP.</div>'
        f'<div class="level-road">{"".join(steps)}</div></div>',
        unsafe_allow_html=True,
    )

    # --- Abzeichen-Galerie ---------------------------------------------------------
    st.markdown(f"#### 🏅 Abzeichen ({unlocked} / {len(badges)})")
    tiles = []
    for badge in badges:
        is_new = badge["key"] in new_achievements["badges"]
        if badge["unlocked"]:
            classes = "badge unlocked" + (" new" if is_new else "")
            text = badge["desc"]
            extra = '<span class="badge-new">NEU</span>' if is_new else ""
        else:
            classes = "badge locked"
            text = f"So geht’s: {badge['hint']}"
            extra = '<span class="badge-lock">🔒</span>'
        tiles.append(f'<div class="{classes}">{extra}<div class="icon">{badge["emoji"]}</div>'
                     f'<div class="title">{badge["title"]}</div><div class="desc">{text}</div></div>')
    st.markdown(f'<div class="badge-grid">{"".join(tiles)}</div>', unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Tab: Sparen (Sparbuch mit Monatsbalken und Serie)
# ---------------------------------------------------------------------------
with tab_savings:
    if section_header("🐷 Dein Sparbuch", "➕ Eintrag" if savings else None, key="add_saving"):
        saving_dialog()

    if recap_year and st.button(f"🎁 Dein Sparjahr {recap_year} ansehen", key="open_recap", width="stretch"):
        recap_dialog()

    if not savings:
        if empty_state("🐷", "Noch nichts gespart",
                       "Trag ein, wann du Geld zur Seite legst. Jeder Monat im Plus "
                       "verlängert deine Serie 🔥, ab 3 Monaten gibt es ein Abzeichen.",
                       "💰 Erste Einzahlung eintragen", key="empty_savings"):
            saving_dialog()
    else:
        by_month = logic.savings_by_month(savings)
        no_flow = {"in": 0.0, "out": 0.0, "net": 0.0}
        this_key = logic.month_key(today)
        this = by_month.get(this_key, no_flow)
        flow = (f"↑ {logic.format_eur(this['in'])} rein · ↓ {logic.format_eur(this['out'])} raus"
                .replace(" €", "&nbsp;€"))

        # Karte 1: dieser Monat, mit Balken bis zur Sparrate aus dem Sparziel
        if goal and goal["monthly_rate"] > 0:
            rate_share = min(max(this["net"], 0) / goal["monthly_rate"], 1)
            # &nbsp; (geschütztes Leerzeichen): "€" rutscht nie allein in die nächste Zeile
            rate_text = logic.format_eur(goal["monthly_rate"]).replace(" ", "&nbsp;")
            month_info = f"{flow}<br>{rate_share:.0%} deiner Sparrate von {rate_text}"
            month_extra = bar_html(rate_share)
        else:
            month_info = f"{flow}<br>Mit einem Sparziel siehst du hier deine Sparrate."
            month_extra = ""
        sign = "−" if this["net"] < 0 else "+" if this["net"] > 0 else ""
        month_card = stat_card_html("📅", logic.month_label(this_key),
                                    f"{sign}{logic.format_eur(abs(this['net']))}", month_info,
                                    "success" if this["net"] >= 0 else "danger", month_extra)

        # Karte 2: die Serie
        if streak["this_month"]:
            streak_info = "Dieser Monat zählt schon ✓"
        elif streak["months"]:
            streak_info = "Spar diesen Monat noch etwas, sonst reißt die Serie."
        else:
            streak_info = "Spar diesen Monat etwas, dann startet deine Serie."
        streak_value = "1 Monat" if streak["months"] == 1 else f"{streak['months']} Monate"
        streak_card = stat_card_html("🔥", "Serie", streak_value, streak_info, "warning")

        # Karte 3: insgesamt
        net_all = sum(m["net"] for m in by_month.values())
        total_card = stat_card_html(
            "🐷", "Insgesamt gespart", f"{'−' if net_all < 0 else ''}{logic.format_eur(abs(net_all))}",
            f"seit {logic.month_label(min(by_month))} · {len(savings)} Einträge", "primary")
        st.markdown(f'<div class="stat-wrap"><div class="stat-grid three">{month_card}{streak_card}{total_card}</div></div>',
                    unsafe_allow_html=True)

        # Diagramm der letzten 6 Monate: Einzahlungen nach oben, Entnahmen nach unten,
        # die Linie zeigt, was unterm Strich übrig blieb.
        months = logic.last_months(today, 6)
        values = [by_month.get(m, no_flow) for m in months]
        labels = [logic.month_label(m, short=True) for m in months]
        fig = go.Figure([
            go.Bar(x=labels, y=[v["in"] for v in values], name="Eingezahlt",
                   marker_color=palette["success"], hovertemplate="%{x}: +%{y:,.2f} €<extra></extra>"),
            go.Bar(x=labels, y=[-v["out"] for v in values], name="Entnommen",
                   marker_color=palette["danger"], hovertemplate="%{x}: %{y:,.2f} €<extra></extra>"),
            go.Scatter(x=labels, y=[v["net"] for v in values], name="Gespart", mode="lines+markers",
                       line=dict(color=palette["primary"], width=3), marker=dict(size=8),
                       hovertemplate="%{x}: gespart %{y:,.2f} €<extra></extra>"),
        ])
        if goal and goal["monthly_rate"] > 0:
            fig.add_hline(y=goal["monthly_rate"], line_dash="dot", line_color=palette["muted"],
                          annotation_text="Sparrate", annotation_position="top left")
        fig.update_layout(
            barmode="relative",  # Entnahmen hängen unter der Nulllinie
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color=palette["text"], family=theme.FONT_FAMILY),
            margin=dict(t=10, b=10, l=10, r=10), height=280,
            # über dem Diagramm; feste Breite, sonst überlappen die Namen, bis die Schrift geladen ist
            legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0, entrywidth=100),
            yaxis=dict(gridcolor=palette["border"], zerolinecolor=palette["muted"], ticksuffix=" €"),
            separators=",.",  # deutsches Zahlenformat
        )
        st.subheader("Die letzten 6 Monate", anchor=False)
        st.plotly_chart(fig, width="stretch", config=CHART_CONFIG)

        st.subheader("Alle Einträge", anchor=False)
        for entry in savings:
            incoming = entry["amount"] > 0
            label = entry["note"] or ("Einzahlung" if incoming else "Entnahme")
            where = logic.format_day(entry["day"])
            if entry["asset_name"]:
                where += f" · auf {html.escape(entry['asset_name'])}"
            with st.container(horizontal=True, vertical_alignment="center", gap="small", wrap=False):
                st.markdown(
                    entry_card_html("💰" if incoming else "💸",
                                    palette["success"] if incoming else palette["danger"], label, where,
                                    f"{'+' if incoming else '−'} {logic.format_eur(abs(entry['amount']))}"),
                    unsafe_allow_html=True, width="stretch",
                )
                if st.button("🗑️", key=f"del_saving_{entry['id']}", help="Löschen"):
                    hint = " (die Buchung auf dem Konto wird zurückgenommen)" if entry["asset_name"] else ""
                    confirm_delete_dialog(f"{label}{hint}", data.delete_saving, entry["id"])

    # --- Abo-Check: kleine Beträge, die jeden Monat weggehen ---
    if section_header("🔁 Abo-Check", "➕ Abo" if subscriptions else None, key="add_subscription"):
        add_subscription_dialog()
    if not subscriptions:
        if empty_state("🔁", "Noch keine Abos", "Streaming, Gym, Apps: Trag deine Abos ein und sieh, was sie "
                       "zusammen kosten und was aus dem Geld werden könnte.", "➕ Erstes Abo eintragen", key="empty_abos"):
            add_subscription_dialog()
    else:
        abo_totals = logic.subscription_totals(subscriptions)
        monthly = abo_totals["active"]
        effect = logic.redirect_to_savings(monthly, saved, goal, assumptions["annual_return"])
        abo_cards = [stat_card_html("🔁", "Deine Abos", logic.format_eur(monthly), "im Monat", "warning"),
                     stat_card_html("📆", "Im Jahr", logic.format_eur(monthly * 12, 0),
                                    f"das sind {monthly * 12 / hourly_wage:.0f} Arbeitsstunden" if hourly_wage
                                    else "alles zusammengerechnet", "info"),
                     stat_card_html("🌱", f"In {logic.WISH_FUTURE_YEARS} Jahren", logic.format_eur(effect["future_value"], 0),
                                    f"könnten daraus werden, bei angenommenen {assumptions['annual_return']:.1f} % "
                                    .replace(".", ",") + "Rendite im Jahr", "success")]
        st.markdown(f'<div class="stat-wrap"><div class="stat-grid three">{"".join(abo_cards)}</div></div>',
                    unsafe_allow_html=True)
        notes = []
        if abo_totals["cancelled"]:
            notes.append(f"💪 Durch Kündigen bleiben dir jetzt <b>{logic.format_eur(abo_totals['cancelled'] * 12, 0)}</b> "
                         "mehr im Jahr.")
        if effect["months_sooner"]:
            # Nur für alle zusammen: Bei einem einzelnen Abo käme durch das Runden fast immer "1 Monat" heraus.
            count = effect["months_sooner"]
            notes.append(f"🎯 Ginge das Geld aus allen laufenden Abos ins Sparen, wärst du "
                         f"<b>{count} {'Monat' if count == 1 else 'Monate'}</b> früher am Ziel.")
        if notes:
            st.markdown(f'<div class="whatif" style="--tone: var(--color-success)">{"<br>".join(notes)}</div>',
                        unsafe_allow_html=True)
        # Laufende zuerst, die teuersten oben
        for sub in sorted(subscriptions, key=lambda s: (s["cancelled"] is not None, -logic.monthly_cost(s))):
            cost = logic.monthly_cost(sub)
            if sub["cancelled"]:
                info, note = f"gekündigt am {logic.format_day(sub['cancelled'])}", "gespart pro Monat"
            else:
                info = (f"{logic.format_eur(cost * 12)} im Jahr" if sub["cycle"] == "monthly"
                        else f"einmal im Jahr {logic.format_eur(sub['amount'])}")
                note = "pro Monat"
            with st.container(horizontal=True, vertical_alignment="center", gap="small", wrap=False,
                              key=f"wish_row_abo_{sub['id']}"):
                st.markdown(entry_card_html("✅" if sub["cancelled"] else "🔁",
                                            palette["success"] if sub["cancelled"] else palette["warning"],
                                            sub["name"], info, logic.format_eur(cost), note),
                            unsafe_allow_html=True, width="stretch")
                if not sub["cancelled"] and st.button("Kündigen", key=f"cancel_abo_{sub['id']}"):
                    cancel_subscription_dialog(sub)
                if st.button("🗑️", key=f"del_abo_{sub['id']}", help="Löschen"):
                    confirm_delete_dialog(sub["name"], data.delete_subscription, sub["id"])

# ---------------------------------------------------------------------------
# Tab 1: Vermögen erfassen und anzeigen
# ---------------------------------------------------------------------------
with tab_assets:
    # Ohne Einträge zeigt der Platzhalter den Button, dann braucht es oben keinen zweiten.
    if section_header("💰 Dein Vermögen", "➕ Vermögenswert hinzufügen" if assets else None,
                      key="add_asset"):
        add_asset_dialog()

    by_category = logic.totals_by_category(assets)
    if not by_category:
        if empty_state("🍩", "Noch keine Einträge",
                       "Leg deinen ersten Vermögenswert an. Hier siehst du dann, "
                       "wie sich dein Vermögen auf die Kategorien verteilt.",
                       "➕ Ersten Vermögenswert anlegen", key="empty_assets"):
            add_asset_dialog()
    else:
        # Donut oben, darunter die Kategorie-Kacheln über die volle Breite. Das CSS-Raster
        # stellt so viele Kacheln nebeneinander, wie Platz ist: am Handy zwei, am großen Bildschirm fünf.
        # (Zwei Spalten nebeneinander wären mit offener Seitenleiste zu schmal.)
        chart_col, tiles_col = st.container(), st.container()
        with chart_col:
            labels = list(by_category)
            # Prozent nur auf Stücken ab 4 %: Bei kleineren passt die Zahl nicht hinein,
            # und außen daneben drängen sich die Beschriftungen (vor allem auf dem Handy).
            shares = [by_category[c] / assets_total if assets_total else 0 for c in labels]
            fig = go.Figure(
                go.Pie(
                    labels=[f"{logic.CATEGORIES[c]} {c}" for c in labels],
                    values=[by_category[c] for c in labels],
                    hole=0.6,  # macht aus dem Kuchen einen Donut
                    marker=dict(colors=[theme.CATEGORY_COLORS[c] for c in labels],
                                line=dict(color=palette["bg"], width=3)),
                    text=[f"{s:.0%}" if s >= 0.04 else "" for s in shares],
                    textinfo="text",
                    textposition="inside",
                    hovertemplate="%{label}<br>%{value:,.2f} €<extra></extra>",
                    sort=True,
                )
            )
            fig.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                font=dict(color=palette["text"], family=theme.FONT_FAMILY),
                margin=dict(t=10, b=10, l=10, r=10),
                height=300,
                # Keine Legende: Die Kategorie-Kacheln direkt darunter zeigen jede Kategorie
                # mit Farbe, Icon und Anteil. Eine Legende daneben wäre doppelt und
                # würde auf dem Handy den Ring schrumpfen lassen oder abgeschnitten.
                showlegend=False,
                annotations=[dict(text=f"<b>{logic.format_eur(assets_total)}</b>",
                                  showarrow=False, font=dict(size=18))],
                separators=",.",  # deutsches Zahlenformat im Tooltip
            )
            st.plotly_chart(fig, width="stretch", config=CHART_CONFIG)

        with tiles_col:
            # Kategorien-Summen als Kacheln, jede in ihrer Kategoriefarbe.
            # Anteil am Vermögen ohne Schulden, sonst ergäbe die Summe mehr als 100 %.
            tiles = []
            for cat in sorted(labels, key=by_category.get, reverse=True):
                color = theme.CATEGORY_COLORS[cat]
                share = by_category[cat] / assets_total if assets_total else 0
                tiles.append(
                    f'<div class="cat-card" style="--c:{color}">'
                    f'<div class="cat-head">{category_icon_html(logic.CATEGORIES[cat], color)}'
                    f'<span>{cat}</span></div>'
                    f'<div class="cat-value">{logic.format_eur(by_category[cat])}</div>'
                    f'<div class="cat-share"><div style="width:{share * 100:.1f}%"></div></div>'
                    f'<div class="cat-note">{share:.0%} vom Vermögen</div></div>'
                )
            st.markdown(f'<div class="cat-grid">{"".join(tiles)}</div>', unsafe_allow_html=True)

        st.subheader("Alle Einträge", anchor=False)
    for asset in assets:
        share = asset["value"] / assets_total if assets_total else 0
        # Eine waagrechte Zeile: links die Karte (nimmt den Platz), rechts die beiden Buttons.
        # wrap=False hält die Buttons auch auf dem Handy neben der Karte.
        with st.container(horizontal=True, vertical_alignment="center", gap="small", wrap=False):
            st.markdown(
                entry_card_html(logic.CATEGORIES[asset["category"]], theme.CATEGORY_COLORS[asset["category"]],
                                asset["name"], asset["category"], logic.format_eur(asset["value"]),
                                f"{share:.0%}"),
                unsafe_allow_html=True, width="stretch",
            )
            # Jeder Button braucht einen eindeutigen key, sonst verwechselt Streamlit sie.
            if st.button("✏️", key=f"edit_{asset['id']}", help="Bearbeiten"):
                edit_asset_dialog(asset)
            if st.button("🗑️", key=f"del_{asset['id']}", help="Löschen"):
                confirm_delete_dialog(asset["name"], data.delete_asset, asset["id"])

# ---------------------------------------------------------------------------
# Tab 2: Schulden erfassen und anzeigen
# ---------------------------------------------------------------------------
with tab_debts:
    if section_header("💳 Deine Schulden", "➕ Schuld eintragen" if debts else None, key="add_debt"):
        add_debt_dialog()

    if not debts:
        if empty_state("💪", "Schuldenfrei!",
                       "Hier ist nichts offen. Zahlst du etwas ab, zum Beispiel einen Ratenkauf, "
                       "trag es hier ein. Schulden werden vom Vermögen abgezogen.",
                       "➕ Schuld eintragen", key="empty_debts"):
            add_debt_dialog()
    else:
        # Eine Zusammenfassung statt dreier Karten: Vermögen und Nettovermögen stehen schon
        # auf der Startseite. Hier zählt, was die Schulden ausmachen.
        card("Offen insgesamt", f"− {logic.format_eur(debts_total)}",
             f"Ohne Schulden läge dein Nettovermögen bei {logic.format_eur(assets_total)} "
             f"statt {logic.format_eur(total)}.", compact=True)
        st.subheader("Alle Einträge", anchor=False)

    # Gleiches Muster wie bei den Vermögenswerten: Karte links, Bearbeiten und Löschen rechts
    for debt in debts:
        with st.container(horizontal=True, vertical_alignment="center", gap="small", wrap=False):
            st.markdown(
                entry_card_html(logic.DEBT_CATEGORIES[debt["category"]], "var(--color-danger)",
                                debt["name"], debt["category"], f"− {logic.format_eur(debt['amount'])}"),
                unsafe_allow_html=True, width="stretch",
            )
            if st.button("✏️", key=f"edit_debt_{debt['id']}", help="Bearbeiten"):
                edit_debt_dialog(debt)
            if st.button("🗑️", key=f"del_debt_{debt['id']}", help="Löschen"):
                confirm_delete_dialog(debt["name"], data.delete_debt, debt["id"])

# ---------------------------------------------------------------------------
# Tab 3: Sparziel
# ---------------------------------------------------------------------------
with tab_goal:
    if not goal:
        if empty_state("🎯", "Noch kein Sparziel",
                       "Wofür sparst du? Setz dir ein Ziel. Hier siehst du dann deinen Fortschritt, "
                       "die Meilensteine und wann du es erreichst.",
                       "🎯 Sparziel setzen", key="empty_goal_tab"):
            goal_dialog()
    else:
        progress = logic.goal_progress(saved, goal["target"])
        months = logic.months_to_goal(saved, goal["target"], goal["monthly_rate"])
        milestones = logic.goal_milestones(saved, goal["target"])
        rate_text = logic.format_eur(goal["monthly_rate"])

        if section_header(f"🎯 {goal['name']}", "✏️ Ziel ändern", key="edit_goal"):
            goal_dialog(goal)
        # Ring links, Meilensteine rechts (auf dem Handy untereinander)
        st.markdown(
            f'<div class="goal-hero">{goal_ring_html(progress, milestones)}'
            f'{milestones_html(milestones, saved, goal["target"])}</div>',
            unsafe_allow_html=True,
        )

        # Der motivierende Satz, je nach Lage
        if months == 0:
            sentence = "🏆 <b>Geschafft!</b> Du hast dein Ziel erreicht. Zeit für ein neues?"
        elif months is None:
            sentence = ("⏸️ Mit 0 € Sparrate kommst du leider nicht ans Ziel. "
                        "Probier unten aus, was schon eine kleine Rate bewirkt.")
        else:
            sentence = (f"📅 Bei deiner Sparrate von <b>{rate_text}</b> erreichst du dein Ziel "
                        f"im <b>{logic.target_month(months)}</b>.")
        st.markdown(f'<div class="goal-sentence">{sentence}</div>', unsafe_allow_html=True)

        # --- Zieldatum: Wie viel muss ich pro Monat sparen, um rechtzeitig fertig zu sein? ---
        if goal["deadline"] and months != 0:
            plan = logic.goal_plan(saved, goal["target"], goal["monthly_rate"], goal["deadline"], today)
            deadline_text = logic.format_day(goal["deadline"])
            left = "1 Monat" if plan["months_left"] == 1 else f"{plan['months_left']} Monate"
            st.markdown("#### 🗓️ Dein Zieldatum")
            if plan["needed_rate"] is None:
                tone, text = "warning", (f"📆 Dein Zieldatum, der <b>{deadline_text}</b>, ist vorbei. "
                                         "Setz über „Ziel ändern“ ein neues Datum.")
            else:
                need = f"<b>{logic.format_eur(plan['needed_rate'])}</b>"
                intro = f"Bis zum <b>{deadline_text}</b> (noch {left}) brauchst du {need} pro Monat."
                if plan["on_track"]:
                    tone, text = "success", f"✅ <b>Auf Kurs.</b> {intro} Mit deinen {rate_text} schaffst du das."
                elif plan["months_late"] is None:
                    tone, text = "warning", f"⚠️ {intro} Ohne Sparrate klappt das nicht."
                else:
                    late = "1 Monat" if plan["months_late"] == 1 else f"{plan['months_late']} Monate"
                    tone, text = "warning", f"⚠️ {intro} Mit {rate_text} bist du <b>{late} zu spät</b>."
            st.markdown(f'<div class="whatif" style="--tone: var(--color-{tone})">{text}</div>',
                        unsafe_allow_html=True)

            # Vergleich mit dem, was laut Sparbuch wirklich übrig bleibt
            average = logic.average_monthly_saving(savings, today)
            if average is not None and plan["needed_rate"]:
                verdict = ("Das reicht für dein Datum. 💪" if average >= plan["needed_rate"]
                           else "Das ist weniger, als du für dein Datum brauchst.")
                st.caption(f"📒 Laut Sparbuch legst du im Schnitt **{logic.format_eur(average)}** pro Monat "
                           f"zurück (letzte 3 Monate). {verdict}")

            if not plan["on_track"] and plan["needed_rate"]:
                if st.button(f"✅ {logic.format_eur(plan['needed_rate'])} als Sparrate übernehmen",
                             key="adopt_needed_rate"):
                    data.save_goal(goal["name"], goal["target"], plan["needed_rate"], goal["deadline"])
                    st.session_state["flash"] = (f"Neue Sparrate: {logic.format_eur(plan['needed_rate'])} "
                                                 f"pro Monat, damit klappt dein Datum 🎯")
                    st.rerun()
        elif months != 0:
            st.caption("💡 Gib deinem Ziel ein Datum (✏️ Ziel ändern), dann rechnet die App aus, "
                       "wie viel du pro Monat sparen musst.")

        c1, c2 = st.columns(2)
        with c1:
            card("Es fehlen noch", logic.format_eur(max(goal["target"] - saved, 0)),
                 f"{logic.format_eur(saved)} von {logic.format_eur(goal['target'])}", compact=True)
        with c2:
            if months == 0:
                card("Restdauer", "0 Monate", "Ziel erreicht", compact=True)
            elif months is None:
                card("Restdauer", "∞", "ohne Sparrate", compact=True)
            else:
                years, rest = divmod(months, 12)
                sub = f"≈ {years} J. {rest} Mon." if years else "weniger als ein Jahr"
                card("Restdauer", f"{months} Monate", sub, compact=True)

        # --- Was wäre, wenn? Sparrate ausprobieren, ohne etwas zu speichern ---
        if months != 0:
            st.markdown("#### 🎚️ Was wäre, wenn …")
            current_rate = float(goal["monthly_rate"])
            # Obergrenze: das Doppelte der Rate, mindestens aber 500 €, auf 50 € gerundet
            slider_max = float(math.ceil(max(current_rate * 2, 500) / 50) * 50)
            # Die Rate steckt im key: Wird das Ziel neu gespeichert, startet der Regler frisch.
            new_rate = st.slider("Monatliche Sparrate", min_value=0.0, max_value=slider_max,
                                 value=current_rate, step=10.0, format="%.0f €",
                                 key=f"whatif_{current_rate}")
            new_months = logic.months_to_goal(saved, goal["target"], new_rate)
            saved_months = logic.months_saved(saved, goal["target"], current_rate, new_rate)

            if new_months is None:
                tone, text = "warning", "Mit 0 € pro Monat kommst du nicht ans Ziel."
            else:
                when = f"im <b>{logic.target_month(new_months)}</b> am Ziel"
                if saved_months is None:  # bisher 0 € Sparrate
                    tone, text = "success", f"Mit <b>{logic.format_eur(new_rate)}</b> pro Monat bist du {when}."
                elif saved_months > 0:
                    word = "Monat" if saved_months == 1 else "Monate"
                    tone, text = "success", (f"Mit <b>{logic.format_eur(new_rate)}</b> pro Monat bist du {when}, "
                                             f"<b>{saved_months} {word} früher</b>. 🚀")
                elif saved_months < 0:
                    word = "Monat" if saved_months == -1 else "Monate"
                    tone, text = "warning", (f"Mit <b>{logic.format_eur(new_rate)}</b> pro Monat bist du {when}, "
                                             f"{-saved_months} {word} später.")
                else:
                    tone, text = "muted", f"Mit <b>{logic.format_eur(new_rate)}</b> pro Monat bist du {when}, wie bisher."
            st.markdown(f'<div class="whatif" style="--tone: var(--color-{tone})">{text}</div>',
                        unsafe_allow_html=True)

            if new_rate != current_rate and st.button(f"✅ {logic.format_eur(new_rate)} als Sparrate übernehmen"):
                data.save_goal(goal["name"], goal["target"], new_rate, goal["deadline"])
                st.session_state["flash"] = f"Neue Sparrate: {logic.format_eur(new_rate)} pro Monat"
                st.rerun()


# ---------------------------------------------------------------------------
# Tab: Wünsche (Kauf-Check und Bedenkzeit)
# ---------------------------------------------------------------------------
def remember_wish(database, name, price):
    """Setzt den geprüften Wunsch auf die Liste und leert die Eingabefelder.

    Läuft als on_click, also vor dem Neustart des Skripts. Nur dann darf man die Werte von
    Eingabefeldern über session_state ändern.
    """
    if not name.strip():
        st.session_state["flash"] = "Gib deinem Wunsch noch einen Namen."
        return
    database.add_wish(name.strip(), price, date.today())
    st.session_state["wish_name"], st.session_state["wish_price"] = "", None
    st.session_state["flash"] = f"⏳ {name.strip()} ist auf der Liste. In {logic.WISH_WAIT_DAYS} Tagen entscheidest du."


with tab_wishes:
    section_header("🛒 Brauchst du das wirklich?")
    st.caption("Prüf einen Kauf, bevor du ihn machst. Dann lass ihn 30 Tage liegen und entscheide in Ruhe.")

    name_col, price_col = st.columns([3, 2])
    wish_name = name_col.text_input("Was möchtest du kaufen?", key="wish_name", max_chars=60,
                                    placeholder="z. B. Neue Kopfhörer")
    wish_price = price_col.number_input("Preis (€)", key="wish_price", min_value=0.01, max_value=10_000_000.0,
                                        value=None, step=10.0, format="%.2f", placeholder="z. B. 250")

    if wish_price:
        check = logic.purchase_check(wish_price, saved, goal, assumptions["annual_return"], hourly_wage)
        time_card = stat_card_html(
            "⏳", "Sparzeit",
            logic.format_duration(check["saving_days"]) if check["saving_days"] else "–",
            f"so lange sparst du dafür mit {logic.format_eur(goal['monthly_rate'], 0)} im Monat"
            if check["saving_days"] else "Mit Sparziel und Sparrate siehst du hier, wie lange du dafür sparst.",
            "warning")
        hours = check["work_hours"]
        work_card = stat_card_html(
            "💼", "Arbeitszeit", (f"{hours:.0f} Std." if hours >= 10 else f"{hours:.1f} Std.".replace(".", ",", 1)) if hours else "–",
            f"bei {logic.format_eur(hourly_wage)} netto pro Stunde" if hours
            else "Trag unten deinen Stundenlohn ein.", "info")
        later_card = stat_card_html(
            "🌱", f"In {logic.WISH_FUTURE_YEARS} Jahren", logic.format_eur(check["future_value"], 0),
            f"könnten daraus werden, bei angenommenen {assumptions['annual_return']:.1f} % Rendite im Jahr"
            .replace(".", ","), "success")
        st.markdown(f'<div class="stat-wrap"><div class="stat-grid three">{time_card}{work_card}{later_card}</div></div>',
                    unsafe_allow_html=True)

        effects = []
        if check["delays_goal"] and check["saving_days"]:
            effects.append(f"🎯 Dein Ziel „{html.escape(goal['name'])}“ rückt um "
                           f"<b>{logic.format_duration(check['saving_days'])}</b> nach hinten.")
        elif goal and not check["delays_goal"]:
            effects.append("🎯 Dein Sparziel bleibt auch nach dem Kauf erreicht.")
        if check["level_after"] < check["level_before"]:
            effects.append(f"⭐ Du fällst von Level {check['level_before']} auf <b>Level {check['level_after']}</b>.")
        if wish_price > max(saved, 0):
            effects.append("⚠️ Das ist mehr, als du an Spargeld hast.")
        if effects:
            st.markdown(f'<div class="whatif" style="--tone: var(--color-warning)">{"<br>".join(effects)}</div>',
                        unsafe_allow_html=True)
        st.button(f"⏳ Erst {logic.WISH_WAIT_DAYS} Tage darüber nachdenken", type="primary", width="stretch",
                  key="remember_wish", on_click=remember_wish, args=(data, wish_name, wish_price))

    with st.expander("💼 Stundenlohn für die Arbeitszeit"):
        new_wage = st.number_input("Was verdienst du netto pro Stunde? (€)", min_value=0.0, max_value=1000.0,
                                   value=float(hourly_wage), step=1.0, format="%.2f", key="hourly_wage_input",
                                   help="Bleibt wie alles andere auf deinem Rechner. 0 blendet die Arbeitszeit aus.")
        if new_wage != hourly_wage:
            data.set_setting("hourly_wage", new_wage)
            st.rerun()

    open_wishes = [w for w in wishes if w["status"] == "open"]
    decided_wishes = [w for w in wishes if w["status"] != "open"]
    wish_stats = logic.wishes_summary(wishes)

    if not wishes and not wish_price:
        empty_state("🧘", "Noch keine Wünsche",
                    "Viele Käufe fühlen sich nach ein paar Wochen nicht mehr wichtig an. "
                    "Gib oben etwas ein, das du gerade haben möchtest.")

    if open_wishes:
        st.subheader("Bedenkzeit läuft", anchor=False)
        for wish in open_wishes:
            wait = logic.wish_wait(wish, today)
            ready = wait["days_left"] == 0
            note = ("Bedenkzeit vorbei: Willst du es immer noch?" if ready
                    else "noch 1 Tag" if wait["days_left"] == 1 else f"noch {wait['days_left']} Tage")
            # Der key ergibt die CSS-Klasse st-key-wish_row_...: Am Handy rutschen die Knöpfe unter die Karte.
            with st.container(horizontal=True, vertical_alignment="center", gap="small", wrap=False,
                              key=f"wish_row_{wish['id']}"):
                st.markdown(
                    f'<div class="wish-card{" ready" if ready else ""}"><div class="wish-head">'
                    f'<span class="wish-name">{html.escape(wish["name"])}</span>'
                    f'<span class="wish-price">{logic.format_eur(wish["price"])}</span></div>'
                    f'{bar_html(wait["progress"])}<div class="wish-note">{"🔔" if ready else "⏳"} {note}</div></div>',
                    unsafe_allow_html=True, width="stretch",
                )
                if st.button("Entscheiden", key=f"decide_{wish['id']}", type="primary" if ready else "secondary"):
                    decide_wish_dialog(wish)
                if st.button("🗑️", key=f"del_wish_{wish['id']}", help="Löschen"):
                    confirm_delete_dialog(wish["name"], data.delete_wish, wish["id"])

    if decided_wishes:
        st.subheader("So hast du entschieden", anchor=False)
        skipped_card = stat_card_html(
            "💪", "Nicht ausgegeben", logic.format_eur(wish_stats["skipped_total"], 0),
            "1 Wunsch losgelassen" if wish_stats["skipped"] == 1 else f"{wish_stats['skipped']} Wünsche losgelassen",
            "success")
        bought_card = stat_card_html(
            "🛍️", "Gekauft", logic.format_eur(wish_stats["bought_total"], 0),
            "1 Wunsch erfüllt" if wish_stats["bought"] == 1 else f"{wish_stats['bought']} Wünsche erfüllt", "primary")
        st.markdown(f'<div class="stat-wrap"><div class="stat-grid two">{skipped_card}{bought_card}</div></div>',
                    unsafe_allow_html=True)
        for wish in sorted(decided_wishes, key=lambda w: w["decided"], reverse=True):
            skipped = wish["status"] == "skipped"
            days = (wish["decided"] - wish["added"]).days
            # "n" für den Dativ: 32 Tage -> nach 32 Tagen
            thought = ("sofort entschieden" if days == 0
                       else f"nach {logic.format_duration(days)}{'n' if days > 1 else ''} entschieden")
            with st.container(horizontal=True, vertical_alignment="center", gap="small", wrap=False):
                st.markdown(
                    entry_card_html("💪" if skipped else "🛍️", palette["success"] if skipped else palette["primary"],
                                    wish["name"], "Verzichtet" if skipped else "Gekauft",
                                    logic.format_eur(wish["price"]), thought),
                    unsafe_allow_html=True, width="stretch",
                )
                if st.button("🗑️", key=f"del_wish_{wish['id']}", help="Löschen"):
                    confirm_delete_dialog(wish["name"], data.delete_wish, wish["id"])


# ---------------------------------------------------------------------------
# Tab: Zukunft (Zeitreise)
# ---------------------------------------------------------------------------
def future_chart(points, travel_months):
    """Gestapelte Flächen: unten Startwert und eigene Raten, oben drauf die Rendite."""
    # Das Diagramm zeigt 10, 20, 30 oder 40 Jahre, damit kurze Reisen nicht am Rand kleben.
    horizon = next(y for y in (10, 20, 30, 40) if y * 12 >= travel_months)
    yearly = points[:horizon * 12 + 1:12]
    years = [today.year + p["month"] // 12 for p in yearly]
    traveled = points[travel_months]
    fig = go.Figure([
        go.Scatter(x=years, y=[p["paid_in"] for p in yearly], name="Ohne Rendite", mode="lines",
                   line=dict(color=palette["primary"], width=2), fill="tozeroy",
                   hovertemplate="%{x}: %{y:,.0f} € ohne Rendite<extra></extra>"),
        go.Scatter(x=years, y=[p["total"] for p in yearly], name="Mit Rendite", mode="lines",
                   line=dict(color=palette["success"], width=3), fill="tonexty",
                   hovertemplate="%{x}: %{y:,.0f} € mit Rendite<extra></extra>"),
        go.Scatter(x=[today.year + travel_months // 12], y=[traveled["total"]], mode="markers",
                   marker=dict(size=14, color=palette["accent"], line=dict(color=palette["bg"], width=2)),
                   name="Du bist hier", hovertemplate="Du bist hier: %{y:,.0f} €<extra></extra>"),
    ])
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=palette["text"], family=theme.FONT_FAMILY),
        margin=dict(t=10, b=10, l=10, r=10), height=300,
        legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0, entrywidth=105, traceorder="normal"),
        xaxis=dict(gridcolor=palette["border"], tickformat="d", nticks=6),
        yaxis=dict(gridcolor=palette["border"], ticksuffix=" €", tickformat=",.0f"),
        separators=",.",
    )
    st.plotly_chart(fig, width="stretch", key="future_chart", config=CHART_CONFIG)


def luck_view(points, spread, travel_months):
    """Glück und Pech: die Spanne der Simulation als Band, dazu drei Zahlen in Worten."""
    horizon = next(y for y in (10, 20, 30, 40) if y * 12 >= travel_months)
    months = range(0, horizon * 12 + 1, 12)
    years = [today.year + month // 12 for month in months]

    def line(name, values, color, **style):
        return go.Scatter(x=years, y=[values[m] for m in months], name=name, mode="lines",
                          hovertemplate="%{x}: %{y:,.0f} €<extra>" + name + "</extra>",
                          line=dict(color=color, width=2), **style)

    fig = go.Figure([
        line("Pech", spread["low"], palette["warning"]),
        line("Glück", spread["high"], palette["success"], fill="tonexty",
             fillcolor=f"rgba({', '.join(str(int(palette['primary'][i:i + 2], 16)) for i in (1, 3, 5))}, 0.18)"),
        line("Mitte", spread["middle"], palette["primary"]),
        line("Eingezahlt", [p["paid_in"] for p in points], palette["muted"], line_dash="dot"),
    ])
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=palette["text"], family=theme.FONT_FAMILY),
        margin=dict(t=10, b=10, l=10, r=10), height=300,
        legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0, entrywidth=85, traceorder="normal"),
        xaxis=dict(gridcolor=palette["border"], tickformat="d", nticks=6),
        yaxis=dict(gridcolor=palette["border"], ticksuffix=" €", tickformat=",.0f"),
        separators=",.",
    )
    st.plotly_chart(fig, width="stretch", key="luck_chart", config=CHART_CONFIG)
    if travel_months:
        # Bewusst gerundet: Die Zahlen sind eine Größenordnung, keine Vorhersage auf den Euro.
        low, middle, high = (logic.format_eur(round(spread[key][travel_months], -2), 0) for key in ("low", "middle", "high"))
        cards = (stat_card_html("🌧️", "Pech", low, "nur jeder zehnte Verlauf endet darunter", "warning")
                 + stat_card_html("⛅", "Mitte", middle, "die Hälfte liegt darüber, die Hälfte darunter", "primary")
                 + stat_card_html("☀️", "Glück", high, "nur jeder zehnte Verlauf endet darüber", "success"))
        st.markdown(f'<div class="stat-wrap"><div class="stat-grid three">{cards}</div></div>', unsafe_allow_html=True)
        st.markdown(f'In **{spread["ahead"][travel_months] * 100:.0f} von 100** Verläufen hast du '
                    f'{today.year + travel_months // 12} mehr, als du eingezahlt hast.')
    st.caption(f"{logic.SIMULATION_RUNS:,} zufällige Verläufe mit {logic.VOLATILITY:.0f} % Schwankung im Jahr, ungefähr wie "
               .replace(",", ".", 1) + "bei einem breiten Aktien-ETF. Echte Krisen können härter ausfallen.")


@st.cache_data(max_entries=20, show_spinner=False)
def luck_range(assets, debts, rate, annual_return, into_depot):
    """Die Simulation für alle 40 Jahre, zwischengespeichert: Der Jahres-Regler liest dann nur ab."""
    return logic.simulate_range(assets, debts, rate, annual_return, logic.MAX_YEARS * 12, into_depot)


@st.fragment
def future_view():
    """Die Zeitreise. Als Fragment startet beim Schieben der Regler nur dieser Teil neu,
    nicht die ganze App. Dadurch reagiert sie viel schneller."""
    settings = {**logic.DEFAULT_ASSUMPTIONS, **data.get_setting("assumptions", {})}
    default_rate = float(goal["monthly_rate"]) if goal else 100.0

    year_col, rate_col = st.columns(2)
    travel_years = year_col.slider("🚀 Wie weit reist du?", 0, logic.MAX_YEARS, 10, format="%d Jahre",
                                   key="future_years")
    rate = rate_col.slider("💰 Sparrate pro Monat", 0.0, float(math.ceil(max(default_rate * 2, 500) / 50) * 50),
                           default_rate, step=10.0, format="%.0f €", key=f"future_rate_{default_rate}")
    with st.expander("⚙️ Annahmen ändern"):
        left, right = st.columns(2)
        annual_return = left.slider("Rendite im Depot pro Jahr", 0.0, 10.0, float(settings["annual_return"]), 0.5,
                                    format="%.1f %%", key="future_return",
                                    help="Eine Annahme, kein Versprechen. In manchen Jahren fallen die Kurse stark.")
        inflation = right.slider("Inflation pro Jahr", 0.0, 10.0, float(settings["inflation"]), 0.5,
                                 format="%.1f %%", key="future_inflation",
                                 help="So viel teurer wird das Leben jedes Jahr.")
        birth_year = left.number_input("Dein Geburtsjahr (optional)", 1920, today.year, settings["birth_year"],
                                       key="future_birth_year", placeholder="z. B. 2002",
                                       help="Dann siehst du, wie alt du bist, und deine Figur altert mit.")
        into_depot = right.toggle("Sparrate geht ins Depot", settings["into_depot"], key="future_into_depot",
                                  help="Aus: Das Geld bleibt auf dem Bankkonto und wächst nicht.")
    chosen = {"annual_return": annual_return, "inflation": inflation, "into_depot": into_depot,
              "birth_year": birth_year}
    if chosen != settings:
        data.set_setting("assumptions", chosen)  # der Assistent rechnet dann mit denselben Annahmen

    # Einmal alle 40 Jahre durchrechnen, danach nur noch ablesen
    points = logic.simulate_future(assets, debts, rate, annual_return, logic.MAX_YEARS * 12, into_depot)
    travel_months = travel_years * 12
    point = points[travel_months]
    future_level = logic.get_level(point["total"])
    year = today.year + travel_years
    age = year - birth_year if birth_year else None

    def when(month):
        """Monat als Text, mit Alter, falls bekannt: 'März 2031 · mit 29'."""
        text = logic.target_month(month, today)
        return f"{text} · mit {logic.month_start(today, month).year - birth_year}" if birth_year else text

    title = "Heute" if travel_years == 0 else when(travel_months)
    power = logic.purchasing_power(point["total"], inflation, travel_months)
    st.markdown(
        f'<div class="hero"><div><div class="hero-label">{title}</div>'
        f'<div class="hero-value">{logic.format_eur(point["total"], 0)}</div>'
        f'<div class="hero-sub">Spargeld · nach heutigen Preisen rund {logic.format_eur(round(power, -2), 0)}</div></div>'
        f'<div class="hero-saved">🌱 Davon Rendite<b>{logic.format_eur(point["gains"], 0)}</b>'
        f'Startwert und Raten: {logic.format_eur(point["paid_in"], 0)}</div></div>',
        unsafe_allow_html=True,
    )

    bubble = "Los geht's!" if travel_years == 0 else f"Grüße aus {year}!"
    home_scene.home_scene(logic.future_assets(assets, point), theme_mode, future_level["number"], figure,
                          key="future_scene", bubble=bubble, year=year, age=age, decimals=0, clickable=False)
    st.caption(f"So sieht dein Zimmer dann aus: {future_level['emoji']} **Level {future_level['number']} · "
               f"{future_level['name']}**. Dinge wie Sneaker und Auto bleiben in der Rechnung unverändert.")

    # Stationen: neue Level und das Sparziel, nach Zeit sortiert
    stations = [(month, logic.LEVELS[number - 1][2], f"Level {number}", logic.LEVELS[number - 1][1])
                for number, month in logic.future_levels(points)]
    if goal and saved < goal["target"]:
        goal_month = logic.first_month_reaching(points, goal["target"])
        if goal_month is not None:
            stations.append((goal_month, "🎯", "Sparziel", html.escape(goal["name"])))
    if stations:
        st.markdown("#### 🗺️ Deine Stationen")
        tiles = [f'<div class="station{" reached" if month <= travel_months else ""}">'
                 f'<span class="station-icon">{emoji}</span><div><div class="station-title">{label}</div>'
                 f'<div class="station-name">{name}</div><div class="station-when">{when(month)}</div></div></div>'
                 for month, emoji, label, name in sorted(stations)]
        st.markdown(f'<div class="stations">{"".join(tiles)}</div>', unsafe_allow_html=True)

    st.markdown("#### 📈 Dein Weg dorthin")
    has_depot = points[0]["depot"] > 0 or (into_depot and rate > 0)
    if has_depot and st.toggle("🎲 Glück und Pech zeigen", key="future_luck",
                               help="Kurse steigen nicht gleichmäßig. So weit können die Ergebnisse auseinanderliegen."):
        luck_view(points, luck_range(assets, debts, rate, annual_return, into_depot), travel_months)
    else:
        future_chart(points, travel_months)

    # Was kostet es, das Sparen aufzuschieben?
    if travel_years >= 10 and rate > 0 and into_depot and annual_return > 0:
        waiting = logic.cost_of_waiting(assets, debts, rate, annual_return, travel_months, 60)
        st.markdown(
            f'<div class="whatif" style="--tone: var(--color-accent)">⏰ <b>Was Warten kostet:</b> Fängst du erst in '
            f'5 Jahren mit der Sparrate an, fehlen dir {year} rund <b>{logic.format_eur(round(waiting["less"], -2), 0)}</b>. '
            f'{logic.format_eur(waiting["own"], 0)} davon sind nicht gesparte Raten, der Rest ist entgangene Rendite.</div>',
            unsafe_allow_html=True)
    st.caption("Das ist ein Rechenbeispiel, keine Prognose und keine Anlageberatung. Echte Kurse schwanken und "
               "können fallen, Steuern und Gebühren fehlen. Schulden bleiben hier unverändert. Der Tab "
               "Sparziel rechnet ohne Rendite, deshalb kann das Datum dort später liegen.")


with tab_future:
    section_header("🔮 Deine Zeitreise")
    st.caption("Was wird aus dir und deinem Zimmer, wenn du dranbleibst? Schieb den Regler in die Zukunft.")
    future_view()

# ---------------------------------------------------------------------------
# Tab 4: KI-Assistent
# ---------------------------------------------------------------------------
TOOL_LABELS = {
    "berechne_monate_bis_betrag": "Monate bis zum Betrag",
    "berechne_noetige_sparrate": "Nötige Sparrate",
    "berechne_zukunft": "Blick in die Zukunft",
    "pruefe_kauf": "Kauf-Check",
}
EXAMPLE_QUESTIONS = [
    "Wie lange brauche ich noch bis 50.000 €?",
    "Wie ist mein Vermögen verteilt?",
    "Wie viel muss ich sparen, um mein Ziel in 12 Monaten zu schaffen?",
    "Kann ich mir Kopfhörer für 300 € leisten?",
    "Was wird aus meinem Geld in 20 Jahren?",
]

# session_state überlebt die Neustarts des Skripts, aber nicht das Neuladen der Seite.
# Zwei Listen: der Verlauf im Format der API und das, was im Chat angezeigt wird.
st.session_state.setdefault("chat_api_history", [])
st.session_state.setdefault("chat_display", [])


# Eigenes, schlichtes Symbol für den Assistenten: ein Funkeln auf dem Farbverlauf der App.
ASSISTANT_AVATAR = (
    '<div class="bot-avatar" aria-hidden="true"><svg viewBox="0 0 32 32">'
    '<path d="M16 5 L18.8 13.2 L27 16 L18.8 18.8 L16 27 L13.2 18.8 L5 16 L13.2 13.2 Z"/>'
    '<circle cx="24.5" cy="7.5" r="2"/></svg></div>'
)
TYPING_HTML = ('<div class="typing" role="status"><span></span><span></span><span></span>'
               '<span class="typing-text">Rechne und formuliere …</span></div>')


def assistant_bubble(key):
    """Zeile mit Avatar links und einer Sprechblase. Gibt die Blase zurück, damit man sie füllen kann.

    Ein st.container mit key bekommt von Streamlit die CSS-Klasse st-key-<key>.
    Darüber gestaltet styles/app.css die Blasen, ohne in Streamlits Innereien zu greifen.
    """
    # wrap=False: der Avatar bleibt auch auf dem Handy links neben der Blase
    row = st.container(horizontal=True, gap="small", vertical_alignment="top", wrap=False)
    with row:
        st.markdown(ASSISTANT_AVATAR, unsafe_allow_html=True, width="content")
        return st.container(key=f"bubble_a_{key}", width="content")


def show_chat_message(message, key):
    if message["role"] == "user":
        # Eigene Fragen rechtsbündig in der Akzentfarbe, wie in Messenger-Apps
        with st.container(horizontal=True, horizontal_alignment="right"):
            with st.container(key=f"bubble_u_{key}", width="content"):
                st.markdown(message["text"])
        return
    with assistant_bubble(key):
        st.markdown(message["text"])
        if message.get("tool_calls"):
            # "compact" ist eine kleine, unauffällige Variante des Aufklappers
            with st.expander("So hat die App gerechnet", icon="🧮", type="compact"):
                for name, tool_input, result in message["tool_calls"]:
                    st.markdown(f"**{TOOL_LABELS.get(name, name)}**")
                    st.json({"eingabe": tool_input, "ergebnis": result}, expanded=False)


def pick_example():
    """Ein Klick auf einen Chip merkt sich die Frage und setzt die Auswahl zurück,
    damit man denselben Chip später noch einmal anklicken kann."""
    st.session_state["pending_question"] = st.session_state["example_pills"]
    st.session_state["example_pills"] = None


with tab_chat:
    st.subheader("✨ Dein Finanzassistent")
    st.caption("Fragen zu deinen Zahlen in der App. Keine Anlageberatung. "
               "Deine erfassten Daten werden dafür an Claude (Anthropic) gesendet.")

    # Zwei Wege zu Claude: das eigene Abo (nur privat, siehe abo.py) oder ein API-Key
    if assistant.uses_abo():
        # Ob du angemeldet bist, prüfen wir nicht vorab (das dauert ein paar Sekunden). Fehlt der
        # Login, kommt bei der ersten Frage die Anleitung dazu.
        key_missing = False
        st.caption("🔗 Über dein eigenes Claude-Abo. Fragen zählen gegen dein Abo-Limit.")
    else:
        key_missing = not assistant.has_api_key()
    if key_missing:
        st.warning(
            "**Kein API-Key gefunden.** So richtest du den Assistenten ein:\n\n"
            "1. Kopiere die Datei `.env.example` und nenne die Kopie `.env`.\n"
            "2. Trage deinen Schlüssel ein: `ANTHROPIC_API_KEY=sk-ant-...`\n"
            "3. Starte die App neu.\n\n"
            "Einen Schlüssel bekommst du unter platform.claude.com.",
            icon="🔑",
        )

    # autoscroll: Neue Nachrichten unten werden automatisch ins Bild gescrollt.
    chat_box = st.container(height=480, border=True, autoscroll=True)
    with chat_box:
        # Die Begrüßung steht immer oben, damit der Chat beim ersten Absenden nicht springt.
        with assistant_bubble("hello"):
            st.markdown("👋 Hi! Ich kenne die Zahlen aus deiner App und rechne mit denselben "
                        "Funktionen wie sie. Frag mich etwas oder tipp unten auf eine Beispielfrage.")
        for index, message in enumerate(st.session_state["chat_display"]):
            show_chat_message(message, index)

    # Beispielfragen als Chips direkt über dem Eingabefeld. Ein Klick wirkt wie eine getippte Frage.
    st.pills("💡 Probier zum Beispiel:", EXAMPLE_QUESTIONS, key="example_pills",
             on_change=pick_example, disabled=key_missing)

    typed = st.chat_input("Stell deine Frage …", disabled=key_missing)
    question = typed or st.session_state.pop("pending_question", None)

    if question:
        user_message = {"role": "user", "text": question}
        next_index = len(st.session_state["chat_display"])
        with chat_box:
            show_chat_message(user_message, next_index)
            # Platzhalter: drei hüpfende Punkte, solange die Antwort unterwegs ist.
            # st.empty() lässt sich später durch die echte Antwort ersetzen.
            waiting = st.empty()
            with waiting.container():
                with assistant_bubble("typing"):
                    st.markdown(TYPING_HTML, unsafe_allow_html=True)
            try:
                answer = assistant.ask(question, st.session_state["chat_api_history"],
                                       assets, debts, goal, wishes=wishes, assumptions=assumptions)
            except Exception as error:  # alle Fehler landen als verständliche Meldung im Chat
                answer = None
                waiting.error(assistant.friendly_error(error))
        if answer:
            reply = {"role": "assistant", "text": answer.text, "tool_calls": answer.tool_calls}
            st.session_state["chat_display"] += [user_message, reply]
            waiting.empty()
            with chat_box:
                show_chat_message(reply, next_index + 1)

    if st.session_state["chat_display"] and st.button("🧹 Chat leeren"):
        st.session_state["chat_api_history"] = []
        st.session_state["chat_display"] = []
        st.rerun()
