"""Streamlit-Oberfläche. Starten mit:  streamlit run app.py

Wichtig zum Verständnis: Streamlit führt dieses Skript bei JEDER Interaktion
(Klick, Formular abschicken) komplett von oben nach unten neu aus.
Deshalb laden wir die Daten jedes Mal frisch aus der Datenbank.
"""

import html

import plotly.graph_objects as go
import streamlit as st

import assistant
import db
import logic

st.set_page_config(page_title="LevelUp Finanzen", page_icon="🚀", layout="wide")

# ---------------------------------------------------------------------------
# Eigenes CSS für den spielerischen Look (Karten, Verläufe, Abzeichen)
# ---------------------------------------------------------------------------
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;600;800&display=swap');
    html, body, [class*="css"], .stMarkdown, button, input { font-family: 'Poppins', sans-serif; }

    .hero {
        background: linear-gradient(135deg, #8B5CF6 0%, #EC4899 55%, #F59E0B 100%);
        border-radius: 24px; padding: 28px 32px; margin-bottom: 20px; color: white;
        box-shadow: 0 10px 40px rgba(139, 92, 246, 0.35);
    }
    .hero h1 { margin: 0; font-size: 2.2rem; font-weight: 800; color: white; }
    .hero p  { margin: 4px 0 0; opacity: 0.9; }

    .card {
        background: #1C1D3A; border: 1px solid #2E2F55; border-radius: 20px;
        padding: 20px 22px; height: 100%;
    }
    .card .label { color: #A5A6D6; font-size: 0.85rem; text-transform: uppercase; letter-spacing: 0.06em; }
    .card .value { font-size: 1.9rem; font-weight: 800; margin-top: 4px; }
    .card .sub   { color: #A5A6D6; font-size: 0.85rem; margin-top: 2px; }
    .card.compact { padding: 14px 16px; }
    .card.compact .value { font-size: 1.15rem; white-space: nowrap; }

    .bar { background: #2E2F55; border-radius: 999px; height: 14px; overflow: hidden; margin-top: 10px; }
    .bar > div { height: 100%; border-radius: 999px;
                 background: linear-gradient(90deg, #22C55E, #8B5CF6, #EC4899); }
    .bar.big { height: 26px; }

    .asset-row {
        display: flex; align-items: center; gap: 14px;
        background: #1C1D3A; border: 1px solid #2E2F55; border-left: 6px solid var(--c);
        border-radius: 14px; padding: 10px 16px;
    }
    .asset-row .emoji { font-size: 1.5rem; }
    .asset-row .name  { font-weight: 600; }
    .asset-row .cat   { color: #A5A6D6; font-size: 0.8rem; }
    .asset-row .val   { margin-left: auto; font-weight: 800; }

    .badge {
        text-align: center; background: #1C1D3A; border: 1px solid #2E2F55;
        border-radius: 18px; padding: 14px 8px; height: 100%;
    }
    .badge .icon  { font-size: 2rem; }
    .badge .title { font-weight: 600; margin-top: 4px; }
    .badge .desc  { color: #A5A6D6; font-size: 0.75rem; }
    .badge.locked { opacity: 0.35; filter: grayscale(1); }
    .badge.unlocked { border-color: #8B5CF6; box-shadow: 0 0 18px rgba(139, 92, 246, 0.35); }
    </style>
    """,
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

# Meldung aus dem vorherigen Durchlauf anzeigen (siehe "flash" weiter unten)
if "flash" in st.session_state:
    st.toast(st.session_state.pop("flash"))
if st.session_state.pop("celebrate", False):
    st.balloons()

# ---------------------------------------------------------------------------
# Kopfbereich: Titel + Kennzahlen
# ---------------------------------------------------------------------------
st.markdown(
    f'<div class="hero"><h1>🚀 LevelUp Finanzen</h1>'
    f'<p>Level {level["number"]} · {level["emoji"]} {level["name"]}</p></div>',
    unsafe_allow_html=True,
)

col1, col2, col3 = st.columns(3)
with col1:
    if debts:
        sub = f"{logic.format_eur(assets_total)} Vermögen − {logic.format_eur(debts_total)} Schulden"
    else:
        sub = f"{len(assets)} Vermögenswerte · keine Schulden"
    card("Nettovermögen", logic.format_eur(total), sub)
with col2:
    if level["next_threshold"] is None:
        card("Level", f'{level["emoji"]} Max-Level', "Du hast alle Level geschafft!",
             bar_html(1.0))
    else:
        missing = level["next_threshold"] - total
        card("Level", f'{level["emoji"]} {level["number"]}',
             f"Noch {logic.format_eur(missing)} bis Level {level['number'] + 1}",
             bar_html(level["progress"]))
with col3:
    unlocked = sum(1 for badge in badges if badge[3])
    card("Abzeichen", f"🏅 {unlocked} / {len(badges)}", "Schalte alle frei!")

st.write("")
tab_assets, tab_debts, tab_goal, tab_chat = st.tabs(
    ["💰 Vermögen", "💳 Schulden", "🎯 Sparziel", "🤖 Assistent"]
)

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
                    marker=dict(colors=[logic.CATEGORY_COLORS[c] for c in labels],
                                line=dict(color="#0F1020", width=3)),
                    texttemplate="%{percent:.0%}",  # Prozent ohne Nachkommastellen
                    hovertemplate="%{label}<br>%{value:,.2f} €<extra></extra>",
                    sort=True,
                )
            )
            fig.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                font=dict(color="#F4F4FF", family="Poppins"),
                margin=dict(t=10, b=10, l=10, r=10),
                height=340,
                legend=dict(orientation="v", x=1, y=0.5),
                annotations=[dict(text=f"<b>{logic.format_eur(assets_total)}</b>",
                                  showarrow=False, font=dict(size=18))],
                separators=",.",  # deutsches Zahlenformat im Tooltip
            )
            st.plotly_chart(fig, width="stretch")

            # Kategorien-Summen als kleine Karten
            columns = st.columns(min(len(labels), 4))
            for i, cat in enumerate(sorted(labels, key=by_category.get, reverse=True)):
                with columns[i % len(columns)]:
                    # Anteil am Vermögen ohne Schulden, sonst ergäbe die Summe mehr als 100 %
                    share = by_category[cat] / assets_total if assets_total else 0
                    card(f"{logic.CATEGORIES[cat]} {cat}", logic.format_eur(by_category[cat]),
                         f"{share:.0%} vom Vermögen", compact=True)
                    st.write("")

    st.subheader("Deine Vermögenswerte")
    if not assets:
        st.caption("Hier erscheinen deine Einträge.")
    for asset in assets:
        row, button = st.columns([12, 1], vertical_alignment="center")
        with row:
            color = logic.CATEGORY_COLORS[asset["category"]]
            # html.escape schützt davor, dass ein Name wie "<script>" als HTML ausgeführt wird.
            st.markdown(
                f'<div class="asset-row" style="--c:{color}">'
                f'<span class="emoji">{logic.CATEGORIES[asset["category"]]}</span>'
                f'<div><div class="name">{html.escape(asset["name"])}</div>'
                f'<div class="cat">{asset["category"]}</div></div>'
                f'<span class="val">{logic.format_eur(asset["value"])}</span></div>',
                unsafe_allow_html=True,
            )
        with button:
            # Jeder Button braucht einen eindeutigen key, sonst verwechselt Streamlit sie.
            if st.button("🗑️", key=f"del_{asset['id']}", help="Löschen"):
                db.delete_asset(asset["id"])
                st.session_state["flash"] = f"{asset['name']} gelöscht"
                st.rerun()

# ---------------------------------------------------------------------------
# Tab 2: Schulden erfassen und anzeigen
# ---------------------------------------------------------------------------
DEBT_COLOR = "#F43F5E"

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
            row, button = st.columns([12, 1], vertical_alignment="center")
            with row:
                st.markdown(
                    f'<div class="asset-row" style="--c:{DEBT_COLOR}">'
                    f'<span class="emoji">{logic.DEBT_CATEGORIES[debt["category"]]}</span>'
                    f'<div><div class="name">{html.escape(debt["name"])}</div>'
                    f'<div class="cat">{debt["category"]}</div></div>'
                    f'<span class="val">− {logic.format_eur(debt["amount"])}</span></div>',
                    unsafe_allow_html=True,
                )
            with button:
                if st.button("🗑️", key=f"del_debt_{debt['id']}", help="Löschen"):
                    db.delete_debt(debt["id"])
                    st.session_state["flash"] = f"{debt['name']} gelöscht"
                    st.rerun()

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
                if total >= target:
                    st.session_state["celebrate"] = True
                st.rerun()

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

    st.subheader("🏅 Abzeichen")
    badge_columns = st.columns(6)
    for column, (icon, title, desc, is_unlocked) in zip(badge_columns, badges):
        with column:
            state = "unlocked" if is_unlocked else "locked"
            st.markdown(
                f'<div class="badge {state}"><div class="icon">{icon}</div>'
                f'<div class="title">{title}</div><div class="desc">{desc}</div></div>',
                unsafe_allow_html=True,
            )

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
