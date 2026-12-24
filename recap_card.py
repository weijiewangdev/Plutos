"""Die Karte zum Jahresrückblick: ein Bild (1080 × 1350) zum Herunterladen und Teilen.

- Python baut die Karte als SVG-Text (card_svg). Das lässt sich ohne Browser testen.
- Eine kleine Komponente zeigt sie als Bild und macht beim Klick im Browser ein PNG daraus:
  SVG laden, auf ein <canvas> zeichnen, als Datei speichern. Es wird nichts hochgeladen.

Datenschutz: Ohne show_amounts stehen weder Beträge noch das Level auf der Karte. Auch das Level
würde verraten, wie viel jemand ungefähr hat (Level 4 heißt mindestens 10.000 €).
Sicherheit: Der Name ist die einzige Eingabe des Nutzers und wird mit html.escape entschärft.
Außerdem wird die Karte als <img> gezeigt, darin führt der Browser grundsätzlich keine Skripte aus.
"""

import html

import streamlit as st

import character
import logic
import theme

WIDTH, HEIGHT = 1080, 1350
FONT = "Poppins, 'Segoe UI', system-ui, sans-serif"


def _text(x, y, text, size, weight=600, anchor="middle", opacity=1):
    return (f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}" '
            f'fill="#FFFFFF" fill-opacity="{opacity}">{html.escape(text)}</text>')


def month_bars(months, x, y, width, height):
    """Ein Balken pro Monat, die Höhe im Verhältnis zum besten Monat. Ohne Zahlen, nur die Form."""
    top = max((net for _, net in months), default=0)
    step = width / 12
    parts = []
    for index in range(12):
        net = months[index][1] if index < len(months) else 0
        bar = max(net / top * height, 10) if net > 0 and top > 0 else 10
        left = x + index * step + step * 0.15
        parts.append(f'<rect x="{left:.1f}" y="{y + height - bar:.1f}" width="{step * 0.7:.1f}" height="{bar:.1f}" '
                     f'rx="8" fill="#FFFFFF" fill-opacity="{0.95 if net > 0 else 0.25}"/>')
        parts.append(_text(round(left + step * 0.35, 1), y + height + 38, logic.MONTH_NAMES[index][0], 26, 600, opacity=0.8))
    return "".join(parts)


def card_svg(recap, figure, level, show_amounts=False):
    """Die fertige Karte als SVG-Text."""
    start, end = theme.hero_stops("dark")
    emoji, type_name, _ = logic.SAVER_TYPES[recap["type"]]
    owner = f"{figure['name']} · " if figure["name"] else ""

    pet = next((pet for pet in logic.PETS if pet[0] == figure["pet"]), None)
    streak = ("🔥", str(recap["longest"]), "Monat am Stück" if recap["longest"] == 1 else "Monate am Stück")
    if recap["thoughtful"] or not pet:
        third = ("🧘", str(recap["thoughtful"]), "Kauf überdacht" if recap["thoughtful"] == 1 else "Käufe überdacht")
    else:
        third = (pet[1], pet[2], "selbst erspart")
    if show_amounts:
        big, below = logic.format_eur(recap["saved"], 0), "gespart" if recap["saved"] > 0 else "unterm Strich"
        facts = [streak, (level["emoji"], f"Level {level['number']}", level["name"]), third]
    else:
        big, below = f"{recap['months_plus']} von {len(recap['months'])}", "Monaten im Plus"
        best = logic.month_label(recap["best"][0]).split()[0] if recap["months_plus"] else "–"
        facts = [streak, ("📅", best, "bester Monat"), third]

    tiles = ""
    for index, (icon, value, label) in enumerate(facts):
        x = 70 + index * 320
        tiles += (f'<rect x="{x}" y="1025" width="300" height="190" rx="32" fill="#000000" fill-opacity="0.24"/>'
                  + _text(x + 150, 1082, icon, 44) + _text(x + 150, 1140, value, 40, 800)
                  + _text(x + 150, 1184, label, 26, opacity=0.9))

    view = "71 50 58 52" if pet else "58 45 57 52"
    shadows = "".join(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="1.6" fill="#000000" fill-opacity="0.25"/>'
                      for cx, cy, rx in ([(86.5, 88, 9), (114, 101, 9)] if pet else [(86.5, 88, 9)]))
    # Ohne Beträge auch keine Krone: Die gibt es erst ab Level 7.
    drawing = character.figure_svg(figure, level["number"] if show_amounts else 1)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" '
        f'font-family="{FONT}">'
        f'<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{start}"/>'
        f'<stop offset="1" stop-color="{end}"/></linearGradient></defs>'
        f'<rect width="{WIDTH}" height="{HEIGHT}" fill="url(#bg)"/>'
        f'<circle cx="960" cy="120" r="260" fill="#FFFFFF" fill-opacity="0.06"/>'
        f'<circle cx="80" cy="900" r="320" fill="#FFFFFF" fill-opacity="0.05"/>'
        + _text(540, 105, f"{owner}Mein Sparjahr {recap['year']}", 44)
        + f'<svg x="230" y="130" width="620" height="420" viewBox="{view}" shape-rendering="crispEdges">'
          f'{shadows}{drawing}</svg>'
        + _text(540, 665, big, 112, 800) + _text(540, 720, below, 38, opacity=0.9)
        + month_bars(recap["months"], 140, 760, 800, 110)
        + _text(540, 980, f"{emoji} Mein Spartyp: {type_name}", 46, 800)
        + tiles + _text(540, 1290, "🚀 LevelUp Finanzen", 32, opacity=0.85) + "</svg>"
    )


CSS = """
.share { font-family: var(--font-family, sans-serif); text-align: center; }
.share img { width: 100%; max-width: 340px; border-radius: var(--radius-lg, 20px); box-shadow: var(--shadow-hero); }
.share button {
    display: block; width: 100%; margin-top: 14px; padding: 10px 16px;
    font: inherit; font-weight: 600; color: white; cursor: pointer;
    background: var(--color-primary-strong); border: 0; border-radius: var(--radius-md, 14px);
}
.share button:hover { filter: brightness(1.1); }
.share button:focus-visible { outline: 3px solid var(--color-primary); outline-offset: 2px; }
.share .error { color: var(--color-danger); font-size: 0.85rem; margin: 8px 0 0; }
"""

JS = """
export default function ({ parentElement, data }) {
    const image = parentElement.querySelector("img");
    const error = parentElement.querySelector(".error");
    image.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(data.svg);
    image.alt = data.alt;
    parentElement.querySelector("button").onclick = async () => {
        error.textContent = "";
        try {
            await image.decode();
            const canvas = document.createElement("canvas");
            canvas.width = data.width;
            canvas.height = data.height;
            canvas.getContext("2d").drawImage(image, 0, 0, data.width, data.height);
            const blob = await new Promise((done) => canvas.toBlob(done, "image/png"));
            if (!blob) throw new Error("kein Bild");
            const link = document.createElement("a");
            link.href = URL.createObjectURL(blob);
            link.download = data.filename;
            link.click();
            setTimeout(() => URL.revokeObjectURL(link.href), 1000);
        } catch {
            error.textContent = "Das Bild ließ sich nicht erstellen. Ein Screenshot geht auch.";
        }
    };
}
"""

_component = st.components.v2.component(
    "recap_card", css=CSS, js=JS,
    html='<div class="share"><img alt=""><button type="button">⬇️ Als Bild speichern</button>'
         '<p class="error" role="status"></p></div>')


def recap_card(recap, figure, level, show_amounts, key="recap_card"):
    """Zeigt die Karte mit dem Button zum Speichern."""
    amount = f", {logic.format_eur(recap['saved'], 0)} gespart" if show_amounts else ""
    _component(data={
        "svg": card_svg(recap, figure, level, show_amounts), "width": WIDTH, "height": HEIGHT,
        "alt": f"Karte: Mein Sparjahr {recap['year']}{amount}, {recap['months_plus']} Monate im Plus, "
               f"Spartyp {logic.SAVER_TYPES[recap['type']][1]}",
        "filename": f"mein-sparjahr-{recap['year']}.png"}, key=key)
