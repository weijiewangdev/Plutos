"""Streamlit-Oberfläche. Starten mit:  streamlit run app.py

Wichtig zum Verständnis: Streamlit führt dieses Skript bei JEDER Interaktion
(Klick, Formular abschicken) komplett von oben nach unten neu aus.
Deshalb laden wir die Daten jedes Mal frisch aus der Datenbank.
"""

import html
from datetime import date
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st

import assistant
import db
import logic
import theme

st.set_page_config(page_title="LevelUp Finanzen", page_icon="🚀", layout="wide")

# ---------------------------------------------------------------------------
# Designsystem einbinden: erst die Variablen aus theme.py, dann das Stylesheet,
# das nur diese Variablen benutzt.
# ---------------------------------------------------------------------------
CSS_FILE = Path(__file__).parent / "styles" / "app.css"
st.markdown(
    f"<style>\n{theme.css_variables()}\n{CSS_FILE.read_text(encoding='utf-8')}\n</style>",
    unsafe_allow_html=True,
)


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

    tone ist der Name einer Farbe aus theme.COLORS (z. B. "success") und färbt Icon und Akzentlinie.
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


@st.dialog("Vermögenswert bearbeiten")
def edit_asset_dialog(asset):
    """Fenster mit einem vorausgefüllten Formular. Speichern schließt es durch den Neustart."""
    with st.form(f"edit_asset_{asset['id']}"):
        new_name = st.text_input("Name", value=asset["name"])
        categories = list(logic.CATEGORIES)
        new_category = st.selectbox(
            "Kategorie", categories, index=categories.index(asset["category"]),
            format_func=lambda c: f"{logic.CATEGORIES[c]} {c}",
        )
        new_value = st.number_input("Aktueller Wert (€)", min_value=0.0, step=10.0, format="%.2f",
                                    value=float(asset["value"]))
        saved = st.form_submit_button("💾 Speichern", type="primary", width="stretch")
    if saved:
        if not new_name.strip():
            st.error("Bitte gib einen Namen ein.")
        else:
            db.update_asset(asset["id"], new_name.strip(), new_category, new_value)
            st.session_state["flash"] = f"{logic.CATEGORIES[new_category]} {new_name.strip()} gespeichert"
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
# Daten laden
# ---------------------------------------------------------------------------
db.init_db()
assets = db.get_assets()
debts = db.get_debts()
goal = db.get_goal()
assets_total = logic.total_assets(assets)  # nur Vermögenswerte, für Diagramm und Anteile
debts_total = logic.total_debts(debts)
total = logic.net_worth(assets, debts)     # Vermögen minus Schulden, für alles andere
level = logic.get_level(total)
badges = logic.get_badges(assets, debts, goal)

# Verlauf: heutigen Stand festhalten (ein Wert pro Tag) und den letzten Stand davor holen.
today = date.today()
if assets or debts:
    db.save_snapshot(today, total)
previous_snapshot = db.get_last_snapshot_before(today)

# Meldung aus dem vorherigen Durchlauf anzeigen (siehe "flash" weiter unten)
if "flash" in st.session_state:
    st.toast(st.session_state.pop("flash"))

# ---------------------------------------------------------------------------
# Neue Erfolge erkennen und feiern
# In der Datenbank steht, welches Level und welche Abzeichen schon gefeiert wurden.
# Was neu dazukommt, wird genau einmal gefeiert und dann gespeichert.
# ---------------------------------------------------------------------------
unlocked_keys = [b["key"] for b in badges if b["unlocked"]]
stored = db.get_setting("achievements_seen")
seen = {"level": stored["level"], "badges": set(stored["badges"])} if stored else None
new_achievements = logic.find_new_achievements(level["number"], unlocked_keys, seen)

if seen is None or new_achievements["level"] or new_achievements["badges"]:
    db.set_setting("achievements_seen", {
        "level": max(level["number"], seen["level"] if seen else 0),
        "badges": sorted(set(unlocked_keys) | (seen["badges"] if seen else set())),
    })

celebration_lines = []
if new_achievements["level"]:
    celebration_lines.append(f"Level {level['number']} erreicht: {level['emoji']} {level['name']}!")
for badge in badges:
    if badge["key"] in new_achievements["badges"]:
        celebration_lines.append(f"Neues Abzeichen: {badge['emoji']} {badge['title']}")
if celebration_lines:
    st.balloons()
    for line in celebration_lines:
        st.toast(f"🎉 {line}")

# ---------------------------------------------------------------------------
# Kopfzeile: Name der App, Level und Abzeichen
# ---------------------------------------------------------------------------
unlocked = len(unlocked_keys)
st.markdown(
    f'<div class="topbar"><span class="brand">🚀 LevelUp Finanzen</span>'
    f'<span class="chips"><span class="chip">{level["emoji"]} Level {level["number"]} · {level["name"]}</span>'
    f'<span class="chip">🏅 {unlocked} / {len(badges)} Abzeichen</span></span></div>',
    unsafe_allow_html=True,
)

tab_home, tab_assets, tab_debts, tab_goal, tab_chat = st.tabs(
    ["🏠 Übersicht", "💰 Vermögen", "💳 Schulden", "🎯 Sparziel", "🤖 Assistent"]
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
        f'<div class="hero">'
        f'<div class="hero-label">Nettovermögen</div>'
        f'<div class="hero-value">{logic.format_eur(total)}</div>'
        f'<div class="hero-change">{change}</div>'
        f'<div class="hero-sub">{breakdown}</div></div>',
        unsafe_allow_html=True,
    )

    # Vier Karten darunter
    category_count = len(logic.totals_by_category(assets))
    asset_info = (f"{len(assets)} Einträge in {category_count} Kategorien" if assets
                  else "Noch keine Einträge")
    if not debts:
        debt_info = "Schuldenfrei 💪"
    else:
        debt_info = "1 offener Posten" if len(debts) == 1 else f"{len(debts)} offene Posten"

    if goal:
        goal_progress = logic.goal_progress(total, goal["target"])
        goal_months = logic.months_to_goal(total, goal["target"], goal["monthly_rate"])
        if goal_months == 0:
            goal_info = f"{html.escape(goal['name'])}: geschafft! 🏆"
        elif goal_months is None:
            goal_info = f"{html.escape(goal['name'])}: mit 0 € Sparrate nicht erreichbar"
        else:
            goal_info = f"{html.escape(goal['name'])}: noch {goal_months} Monate"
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
    st.markdown(f'<div class="stat-grid">{"".join(cards)}</div>', unsafe_allow_html=True)

    # --- XP-Leiste bis zum nächsten Level ---------------------------------------
    st.markdown("#### ⭐ Dein Level")
    if level["next_threshold"] is None:
        xp_next = "Höchstes Level erreicht 🚀"
        xp_scale = f"<span>{logic.format_eur(total)}</span>"
    else:
        xp_next = (f"noch <b>{logic.format_eur(level['next_threshold'] - total)}</b> bis Level "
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
# Tab 1: Vermögen erfassen und anzeigen
# ---------------------------------------------------------------------------
with tab_assets:
    left, right = st.columns([1, 1.4], gap="large")

    with left:
        st.subheader("Neuen Vermögenswert hinzufügen")
        # Ein Formular schickt alle Felder gemeinsam ab, erst beim Klick auf den Button.
        with st.form("asset_form", clear_on_submit=True):
            name = st.text_input("Name", placeholder="z. B. Jordan 1 Chicago")
            category = st.selectbox(
                "Kategorie",
                list(logic.CATEGORIES),
                format_func=lambda c: f"{logic.CATEGORIES[c]} {c}",
            )
            value = st.number_input("Aktueller Wert (€)", min_value=0.0, step=10.0, format="%.2f")
            submitted = st.form_submit_button("➕ Hinzufügen", width="stretch")

        if submitted:
            if not name.strip():
                st.error("Bitte gib einen Namen ein.")
            else:
                db.add_asset(name.strip(), category, value)
                # st.rerun() startet das Skript neu, damit alle Zahlen oben aktuell sind.
                # Den Toast merken wir uns in session_state, weil er sonst beim Neustart verloren ginge.
                st.session_state["flash"] = f"{logic.CATEGORIES[category]} {name.strip()} hinzugefügt! +XP"
                st.rerun()

    with right:
        st.subheader("Verteilung nach Kategorie")
        by_category = logic.totals_by_category(assets)
        if not by_category:
            st.info("Noch keine Daten. Füge links deinen ersten Vermögenswert hinzu! 🌱")
        else:
            labels = list(by_category)
            fig = go.Figure(
                go.Pie(
                    labels=[f"{logic.CATEGORIES[c]} {c}" for c in labels],
                    values=[by_category[c] for c in labels],
                    hole=0.6,  # macht aus dem Kuchen einen Donut
                    marker=dict(colors=[theme.CATEGORY_COLORS[c] for c in labels],
                                line=dict(color=theme.COLORS["bg"], width=3)),
                    texttemplate="%{percent:.0%}",  # Prozent ohne Nachkommastellen
                    hovertemplate="%{label}<br>%{value:,.2f} €<extra></extra>",
                    sort=True,
                )
            )
            fig.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                font=dict(color=theme.COLORS["text"], family=theme.FONT_FAMILY),
                margin=dict(t=10, b=10, l=10, r=10),
                height=340,
                legend=dict(orientation="v", x=1, y=0.5),
                annotations=[dict(text=f"<b>{logic.format_eur(assets_total)}</b>",
                                  showarrow=False, font=dict(size=18))],
                separators=",.",  # deutsches Zahlenformat im Tooltip
            )
            st.plotly_chart(fig, width="stretch")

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

    st.subheader("Deine Vermögenswerte")
    if not assets:
        st.caption("Hier erscheinen deine Einträge.")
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
                confirm_delete_dialog(asset["name"], db.delete_asset, asset["id"])

# ---------------------------------------------------------------------------
# Tab 2: Schulden erfassen und anzeigen
# ---------------------------------------------------------------------------
with tab_debts:
    left, right = st.columns([1, 1.4], gap="large")

    with left:
        st.subheader("Neue Schuld hinzufügen")
        with st.form("debt_form", clear_on_submit=True):
            debt_name = st.text_input("Name", placeholder="z. B. Handy-Ratenkauf")
            debt_category = st.selectbox(
                "Art",
                list(logic.DEBT_CATEGORIES),
                format_func=lambda c: f"{logic.DEBT_CATEGORIES[c]} {c}",
            )
            debt_amount = st.number_input("Offener Betrag (€)", min_value=0.0, step=10.0, format="%.2f")
            debt_submitted = st.form_submit_button("➕ Hinzufügen", width="stretch")

        if debt_submitted:
            if not debt_name.strip():
                st.error("Bitte gib einen Namen ein.")
            else:
                db.add_debt(debt_name.strip(), debt_category, debt_amount)
                st.session_state["flash"] = f"{logic.DEBT_CATEGORIES[debt_category]} {debt_name.strip()} erfasst"
                st.rerun()

        st.caption("Trage hier ein, was du noch zurückzahlen musst. "
                   "Schulden werden vom Vermögen abgezogen.")

    with right:
        st.subheader("Deine Bilanz")
        c1, c2, c3 = st.columns(3)
        with c1:
            card("Vermögen", logic.format_eur(assets_total), compact=True)
        with c2:
            card("Schulden", f"− {logic.format_eur(debts_total)}", compact=True)
        with c3:
            card("Nettovermögen", logic.format_eur(total), compact=True)
        st.write("")

        if not debts:
            st.success("Keine Schulden erfasst. Stark! 💪")
        for debt in debts:
            with st.container(horizontal=True, vertical_alignment="center", gap="small", wrap=False):
                st.markdown(
                    entry_card_html(logic.DEBT_CATEGORIES[debt["category"]], theme.DEBT_COLOR,
                                    debt["name"], debt["category"], f"− {logic.format_eur(debt['amount'])}"),
                    unsafe_allow_html=True, width="stretch",
                )
                if st.button("🗑️", key=f"del_debt_{debt['id']}", help="Löschen"):
                    confirm_delete_dialog(debt["name"], db.delete_debt, debt["id"])

# ---------------------------------------------------------------------------
# Tab 3: Sparziel
# ---------------------------------------------------------------------------
with tab_goal:
    left, right = st.columns([1, 1.4], gap="large")

    with left:
        st.subheader("Dein Sparziel")
        with st.form("goal_form"):
            goal_name = st.text_input("Wofür sparst du?", value=goal["name"] if goal else "",
                                      placeholder="z. B. Erstes eigenes Auto")
            target = st.number_input("Zielbetrag (€)", min_value=1.0, step=100.0, format="%.2f",
                                     value=float(goal["target"]) if goal else 10_000.0)
            monthly_rate = st.number_input("Monatliche Sparrate (€)", min_value=0.0, step=10.0,
                                           format="%.2f",
                                           value=float(goal["monthly_rate"]) if goal else 200.0)
            saved = st.form_submit_button("💾 Ziel speichern", width="stretch")

        if saved:
            if not goal_name.strip():
                st.error("Bitte gib deinem Ziel einen Namen.")
            else:
                db.save_goal(goal_name.strip(), target, monthly_rate)
                st.session_state["flash"] = "🎯 Sparziel gespeichert!"
                st.rerun()  # ist das Ziel schon erreicht, feiert das Abzeichen „Ziel erreicht“

        st.caption("Als bereits gespart zählt dein aktuelles Nettovermögen (Vermögen minus Schulden).")

    with right:
        if not goal:
            st.info("Setze links ein Sparziel, um deinen Fortschritt zu sehen. 🎯")
        else:
            progress = logic.goal_progress(total, goal["target"])
            months = logic.months_to_goal(total, goal["target"], goal["monthly_rate"])

            st.subheader(f"🎯 {goal['name']}")
            st.markdown(f"### {progress:.0%} geschafft")
            st.markdown(bar_html(progress, big=True), unsafe_allow_html=True)
            st.caption(f"{logic.format_eur(total)} von {logic.format_eur(goal['target'])}")
            st.write("")

            c1, c2 = st.columns(2)
            with c1:
                card("Es fehlen noch", logic.format_eur(max(goal["target"] - total, 0)))
            with c2:
                if months == 0:
                    card("Restdauer", "🏆 Geschafft!", "Zeit für ein neues Ziel")
                elif months is None:
                    card("Restdauer", "∞", "Mit 0 € Sparrate erreichst du das Ziel nie")
                else:
                    years, rest = divmod(months, 12)
                    sub = f"≈ {years} J. {rest} Mon. · Ziel im {logic.target_month(months)}" if years \
                        else f"Ziel im {logic.target_month(months)}"
                    card("Restdauer", f"{months} Monate", sub)


# ---------------------------------------------------------------------------
# Tab 4: KI-Assistent
# ---------------------------------------------------------------------------
TOOL_LABELS = {
    "berechne_monate_bis_betrag": "Monate bis zum Betrag",
    "berechne_noetige_sparrate": "Nötige Sparrate",
}
EXAMPLE_QUESTIONS = [
    "Wie lange brauche ich noch bis 50.000 €?",
    "Wie ist mein Vermögen verteilt?",
    "Wie viel muss ich sparen, um mein Ziel in 12 Monaten zu schaffen?",
]

# session_state überlebt die Neustarts des Skripts, aber nicht das Neuladen der Seite.
# Zwei Listen: der Verlauf im Format der API und das, was im Chat angezeigt wird.
st.session_state.setdefault("chat_api_history", [])
st.session_state.setdefault("chat_display", [])


def show_chat_message(message):
    with st.chat_message(message["role"], avatar="🧑" if message["role"] == "user" else "🤖"):
        st.markdown(message["text"])
        if message.get("tool_calls"):
            with st.expander("🧮 So hat die App gerechnet"):
                for name, tool_input, result in message["tool_calls"]:
                    st.markdown(f"**{TOOL_LABELS.get(name, name)}**")
                    st.json({"eingabe": tool_input, "ergebnis": result}, expanded=False)


with tab_chat:
    st.subheader("🤖 Dein Finanzassistent")
    st.caption("Fragen zu deinen Zahlen in der App. Keine Anlageberatung. "
               "Deine erfassten Daten werden dafür an die Claude API gesendet.")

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

    chat_box = st.container(height=480, border=True)
    with chat_box:
        if not st.session_state["chat_display"]:
            st.markdown("👋 Hi! Frag mich zum Beispiel:")
        for message in st.session_state["chat_display"]:
            show_chat_message(message)

    # Beispielfragen als Buttons. Ein Klick wirkt wie eine getippte Frage.
    question = None
    example_columns = st.columns(len(EXAMPLE_QUESTIONS))
    for column, example in zip(example_columns, EXAMPLE_QUESTIONS):
        if column.button(example, disabled=key_missing, width="stretch"):
            question = example

    typed = st.chat_input("Stell deine Frage …", disabled=key_missing)
    question = typed or question

    if question:
        user_message = {"role": "user", "text": question}
        with chat_box:
            show_chat_message(user_message)
            with st.spinner("Denke nach …"):
                try:
                    answer = assistant.ask(question, st.session_state["chat_api_history"],
                                           assets, debts, goal)
                except Exception as error:  # alle Fehler landen als verständliche Meldung im Chat
                    answer = None
                    st.error(assistant.friendly_error(error))
        if answer:
            reply = {"role": "assistant", "text": answer.text, "tool_calls": answer.tool_calls}
            st.session_state["chat_display"] += [user_message, reply]
            with chat_box:
                show_chat_message(reply)

    if st.session_state["chat_display"] and st.button("🧹 Chat leeren"):
        st.session_state["chat_api_history"] = []
        st.session_state["chat_display"] = []
        st.rerun()
