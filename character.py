"""Deine Figur: Aussehen, Haustiere und die Pixel-Zeichnung.

Die Figur kommt an drei Stellen vor: im Zimmer (home_scene.py), in der Vorschau beim Gestalten
und auf der Karte vom Jahresrückblick (recap_card.py). Gezeichnet ist sie nur einmal, in FIGURE.
Darin stehen alle Varianten übereinander. Kleine Markierungen sagen, wann ein Teil sichtbar ist:

    data-part="hair:lang"       nur bei dieser Auswahl     (data-not-part: nur ohne sie)
    data-min-level="7"          erst ab diesem Level       (data-max-level: nur bis dahin)
    data-min-age="45"           erst ab diesem Alter (Zeitreise)

Im Zimmer blendet JavaScript die Teile ein und aus, für die beiden anderen Bilder macht das
figure_svg() in Python. Die Farben kommen über Klassen (.skin, .hair, .shirt, .shirt-dark).
"""

import re
import xml.etree.ElementTree as ET

import logic
import theme

# Auswahl: Schlüssel -> (Beschriftung, Farbe). Gespeichert wird nur der Schlüssel.
SKINS = {
    "hell": ("Hell", "#F5C6A0"), "warm": ("Warm", "#E0A878"),
    "oliv": ("Oliv", "#C68B59"), "braun": ("Braun", "#935D37"), "dunkel": ("Dunkel", "#70452A"),
}
HAIR_COLORS = {
    "schwarz": ("Schwarz", "#1F2937"), "braun": ("Braun", "#6B3F1D"), "blond": ("Blond", "#E3B04B"),
    "rot": ("Rot", "#B4451F"), "pink": ("Pink", "#EC4899"), "blau": ("Blau", "#3B82F6"),
}
SHIRTS = {
    "violett": ("Violett", "#8B5CF6"), "pink": ("Pink", "#EC4899"), "gruen": ("Grün", "#16A34A"),
    "blau": ("Blau", "#0284C7"), "orange": ("Orange", "#EA580C"), "schwarz": ("Schwarz", "#374151"),
}
HAIRS = {"kurz": "Kurz", "lang": "Lang", "locken": "Locken", "dutt": "Dutt", "glatze": "Ohne Haare"}
EXTRAS = {"keins": "Nichts", "brille": "👓 Brille", "cap": "🧢 Cap", "kopfhoerer": "🎧 Kopfhörer"}
GREY_HAIR = "#D1D5DB"      # Zeitreise: ab 65
GREY_FROM_AGE = 65

NAME_MAX = 20
# pet: "auto" = immer das neueste freigeschaltete Tier, "keins" oder ein Schlüssel aus logic.PETS
DEFAULT = {"name": "", "skin": "hell", "hair": "kurz", "hair_color": "schwarz",
           "shirt": "violett", "extra": "keins", "pet": "auto"}
CHOICES = {"skin": SKINS, "hair": HAIRS, "hair_color": HAIR_COLORS, "shirt": SHIRTS, "extra": EXTRAS}

FIGURE = """
<g class="hero-char">
  <!-- Kopf -->
  <rect class="skin" x="82" y="58" width="9" height="10"/>
  <g class="hair">
    <g data-not-part="hair:glatze"><rect x="81" y="57" width="11" height="4"/><rect x="80" y="59" width="2" height="4"/></g>
    <g data-part="hair:lang"><rect x="79" y="59" width="3" height="12"/><rect x="91" y="58" width="3" height="13"/></g>
    <g data-part="hair:locken">
      <rect x="80" y="56" width="3" height="3"/><rect x="85" y="55" width="3" height="3"/><rect x="90" y="56" width="3" height="3"/>
      <rect x="79" y="59" width="3" height="5"/><rect x="91" y="59" width="3" height="5"/><rect x="83" y="61" width="2" height="1"/>
    </g>
    <g data-part="hair:dutt"><rect x="84" y="53" width="5" height="3"/><rect x="85" y="52" width="3" height="5"/></g>
  </g>
  <rect fill="#1F2937" x="84" y="63" width="1" height="2"/><rect fill="#1F2937" x="88" y="63" width="1" height="2"/>
  <rect fill="#D9705F" x="85" y="66" width="3" height="1"/>
  <!-- Körper -->
  <rect class="shirt" x="80" y="68" width="13" height="11"/>
  <rect class="shirt-dark" x="80" y="77" width="13" height="2"/>
  <g class="hair" data-part="hair:lang"><rect x="80" y="68" width="2" height="4"/><rect x="91" y="68" width="2" height="4"/></g>
  <rect class="skin" x="78" y="69" width="2" height="8"/><rect class="skin" x="93" y="69" width="2" height="8"/>
  <rect fill="#FCD34D" x="85" y="71" width="3" height="3"/>
  <rect fill="#334155" x="81" y="79" width="11" height="7"/>
  <rect fill="#1E293B" x="86" y="81" width="1" height="5"/>
  <rect fill="#F8FAFC" x="80" y="86" width="6" height="2"/><rect fill="#F8FAFC" x="87" y="86" width="6" height="2"/>
  <!-- Zeitreise: graue Schläfen, dann eine Brille. Ganz graue Haare kommen über die Haarfarbe. -->
  <g data-min-age="45" data-not-part="hair:glatze" fill="#9CA3AF">
    <rect x="80" y="60" width="2" height="3"/><rect x="91" y="58" width="1" height="3"/>
  </g>
  <g data-min-age="55" data-not-part="extra:brille" fill="#7C3AED">
    <rect x="83" y="62" width="3" height="1"/><rect x="87" y="62" width="3" height="1"/>
    <rect x="83" y="65" width="3" height="1"/><rect x="87" y="65" width="3" height="1"/><rect x="86" y="63" width="1" height="1"/>
  </g>
  <!-- Extras -->
  <g data-part="extra:brille" fill="#0F172A">
    <rect x="82" y="62" width="4" height="1"/><rect x="87" y="62" width="4" height="1"/>
    <rect x="82" y="65" width="4" height="1"/><rect x="87" y="65" width="4" height="1"/>
    <rect x="82" y="63" width="1" height="2"/><rect x="90" y="63" width="1" height="2"/><rect x="86" y="63" width="1" height="1"/>
  </g>
  <g data-part="extra:cap" data-max-level="6">
    <rect fill="#EF4444" x="81" y="55" width="11" height="4"/><rect fill="#B91C1C" x="80" y="59" width="17" height="1"/>
    <rect fill="#F8FAFC" x="85" y="56" width="3" height="2"/>
  </g>
  <g data-part="extra:kopfhoerer">
    <rect fill="#38BDF8" x="81" y="56" width="11" height="1"/><rect fill="#38BDF8" x="80" y="57" width="1" height="4"/>
    <rect fill="#38BDF8" x="92" y="57" width="1" height="4"/>
    <rect fill="#0369A1" x="79" y="61" width="3" height="4"/><rect fill="#0369A1" x="91" y="61" width="3" height="4"/>
  </g>
  <!-- Level 7: Krone -->
  <g data-min-level="7" fill="#F59E0B">
    <rect x="82" y="55" width="9" height="2"/>
    <rect x="82" y="53" width="1" height="2"/><rect x="86" y="52" width="1" height="3"/><rect x="90" y="53" width="1" height="2"/>
    <rect fill="#EF4444" x="86" y="55" width="1" height="1"/>
  </g>
</g>
<!-- Haustiere: sitzen vor dem Schreibtisch und schauen zur Figur -->
<g class="pet" data-part="pet:hamster">
  <rect fill="#D9A066" x="109" y="94" width="8" height="6"/><rect fill="#D9A066" x="106" y="93" width="6" height="6"/>
  <rect fill="#B7793F" x="107" y="92" width="1" height="1"/><rect fill="#B7793F" x="110" y="92" width="1" height="1"/>
  <rect fill="#F8E3C4" x="109" y="98" width="6" height="2"/><rect fill="#1F2937" x="107" y="95" width="1" height="1"/>
  <rect fill="#F9A8D4" x="108" y="97" width="1" height="1"/><rect fill="#1F2937" x="105" y="96" width="1" height="1"/>
  <rect fill="#F9A8D4" x="107" y="100" width="2" height="1"/><rect fill="#F9A8D4" x="114" y="100" width="2" height="1"/>
</g>
<g class="pet" data-part="pet:katze">
  <g class="tail" fill="#F59E0B"><rect x="120" y="89" width="2" height="7"/><rect x="121" y="87" width="2" height="3"/></g>
  <rect fill="#F59E0B" x="110" y="93" width="11" height="6"/><rect fill="#F59E0B" x="105" y="88" width="8" height="7"/>
  <rect fill="#F59E0B" x="105" y="86" width="2" height="2"/><rect fill="#F59E0B" x="111" y="86" width="2" height="2"/>
  <rect fill="#B45309" x="114" y="93" width="1" height="3"/><rect fill="#B45309" x="117" y="93" width="1" height="3"/>
  <rect fill="#B45309" x="108" y="88" width="2" height="1"/>
  <rect fill="#1F2937" x="106" y="90" width="1" height="2"/><rect fill="#1F2937" x="110" y="90" width="1" height="2"/>
  <rect fill="#FDE8D0" x="107" y="92" width="3" height="2"/><rect fill="#EC4899" x="108" y="92" width="1" height="1"/>
  <rect fill="#FDE8D0" x="110" y="99" width="2" height="2"/><rect fill="#FDE8D0" x="118" y="99" width="2" height="2"/>
</g>
<g class="pet" data-part="pet:hund">
  <g class="tail" fill="#A0622D"><rect x="121" y="87" width="2" height="6"/></g>
  <rect fill="#A0622D" x="110" y="91" width="12" height="7"/><rect fill="#A0622D" x="105" y="85" width="9" height="8"/>
  <rect fill="#6B3F1D" x="104" y="85" width="2" height="6"/><rect fill="#6B3F1D" x="113" y="85" width="2" height="6"/>
  <rect fill="#F8E3C4" x="107" y="89" width="5" height="4"/><rect fill="#1F2937" x="109" y="89" width="2" height="1"/>
  <rect fill="#1F2937" x="107" y="87" width="1" height="2"/><rect fill="#1F2937" x="111" y="87" width="1" height="2"/>
  <rect fill="#F472B6" x="109" y="92" width="1" height="2"/>
  <rect fill="#EF4444" x="110" y="93" width="4" height="1"/><rect fill="#FCD34D" x="111" y="94" width="1" height="1"/>
  <rect fill="#F8E3C4" x="111" y="98" width="3" height="3"/><rect fill="#F8E3C4" x="118" y="98" width="3" height="3"/>
</g>
<g class="pet" data-part="pet:drache">
  <g class="fire"><rect fill="#F59E0B" x="98" y="89" width="5" height="2"/><rect fill="#FDE68A" x="101" y="89" width="2" height="1"/></g>
  <g class="tail" fill="#16A34A"><rect x="121" y="94" width="5" height="2"/><rect x="125" y="91" width="2" height="4"/></g>
  <rect fill="#22C55E" x="110" y="89" width="12" height="9"/><rect fill="#22C55E" x="105" y="83" width="8" height="8"/>
  <rect fill="#22C55E" x="103" y="87" width="3" height="4"/><rect fill="#15803D" x="103" y="88" width="1" height="1"/>
  <rect fill="#FDE68A" x="106" y="81" width="1" height="2"/><rect fill="#FDE68A" x="111" y="81" width="1" height="2"/>
  <rect fill="#FFFFFF" x="106" y="85" width="2" height="2"/><rect fill="#1F2937" x="106" y="86" width="1" height="1"/>
  <rect fill="#BBF7D0" x="111" y="93" width="4" height="5"/>
  <rect fill="#8B5CF6" x="115" y="84" width="3" height="8"/><rect fill="#8B5CF6" x="118" y="86" width="3" height="5"/>
  <rect fill="#15803D" x="111" y="98" width="3" height="3"/><rect fill="#15803D" x="118" y="98" width="3" height="3"/>
</g>
"""


def resolve(stored, savings):
    """Macht aus der gespeicherten Auswahl eine gültige Figur.

    Unbekannte Werte (z. B. nach einem Update) werden durch den Standard ersetzt. Ein Haustier
    bekommt man nur, wenn es laut Sparbuch freigeschaltet ist. "auto" wird zum neuesten Tier.
    """
    figure = {**DEFAULT, **{k: v for k, v in (stored or {}).items() if k in DEFAULT}}
    for field, options in CHOICES.items():
        if figure[field] not in options:
            figure[field] = DEFAULT[field]
    figure["name"] = str(figure["name"]).strip()[:NAME_MAX]
    unlocked = [pet["key"] for pet in logic.pets(savings) if pet["unlocked"]]
    if figure["pet"] != "keins" and figure["pet"] not in unlocked:
        figure["pet"] = unlocked[-1] if unlocked else "keins"
    return figure


def colors(figure, age=None):
    """Die Farben der Figur, passend zu den Klassen in FIGURE."""
    shirt = SHIRTS[figure["shirt"]][1]
    grey = (age or 0) >= GREY_FROM_AGE
    return {"skin": SKINS[figure["skin"]][1],
            "hair": GREY_HAIR if grey else HAIR_COLORS[figure["hair_color"]][1],
            "shirt": shirt, "shirt-dark": theme.darken(shirt, 0.18)}


def _visible(element, figure, level, age):
    """Dieselbe Regel wie im JavaScript von home_scene.py."""
    get = element.get

    def chosen(part):
        field, value = part.split(":")
        return figure[field] == value

    return (level >= int(get("data-min-level", 0)) and level <= int(get("data-max-level", 99))
            and (age or 0) >= int(get("data-min-age", 0))
            and (get("data-part") is None or chosen(get("data-part")))
            and (get("data-not-part") is None or not chosen(get("data-not-part"))))


def figure_svg(figure, level=1, age=None):
    """Nur die sichtbaren Teile, mit fest eingetragenen Farben: ein Bild, das ohne CSS und JS auskommt."""
    root = ET.fromstring(f"<g>{FIGURE}</g>")
    palette = colors(figure, age)

    def clean(parent):
        for child in list(parent):
            if not _visible(child, figure, level, age):
                parent.remove(child)
                continue
            if child.get("class") in palette:
                child.set("fill", palette[child.get("class")])
            child.attrib = {k: v for k, v in child.attrib.items() if k != "class" and not k.startswith("data-")}
            clean(child)

    clean(root)
    return re.sub(r">\s+<", "><", ET.tostring(root, encoding="unicode"))


def preview_svg(figure, level=1):
    """Vorschau beim Gestalten: Figur und Haustier vor einer Zimmerwand."""
    has_pet = figure["pet"] != "keins"
    x, width = (66, 68) if has_pet else (52, 68)
    return (f'<svg class="figure-preview" viewBox="{x} 48 {width} 56" shape-rendering="crispEdges" role="img" '
            f'aria-label="Vorschau deiner Figur"><rect class="fp-wall" x="{x}" y="48" width="{width}" height="32"/>'
            f'<rect class="fp-floor" x="{x}" y="80" width="{width}" height="24"/>{figure_svg(figure, level)}</svg>')
