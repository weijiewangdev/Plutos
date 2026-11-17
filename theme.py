"""Designsystem: alle Farben, Schriften, Abstände, Radien und Schatten an einer Stelle.

- styles/app.css benutzt diese Werte als CSS-Variablen (z. B. var(--color-primary)).
  app.py erzeugt die Variablen mit css_variables() und bindet sie zusammen mit der CSS-Datei ein.
- Plotly-Diagramme lesen die Python-Werte direkt, weil sie kein CSS verstehen.
- .streamlit/config.toml färbt Streamlits eigene Bausteine (Buttons, Eingabefelder).
  TOML kann kein Python einbinden, deshalb prüft tests/test_theme.py, dass die Werte dort
  mit dieser Datei übereinstimmen.

Es gibt zwei Farbpaletten, "dark" und "light". Alles andere (Schrift, Abstände, Radien)
ist in beiden Varianten gleich.
"""

# --- Farben -----------------------------------------------------------------
PALETTES = {
    "dark": {
        # Marke
        "primary": "#8B5CF6",   # Violett: Buttons, Fokus, aktive Tabs, freigeschaltete Abzeichen
        "primary_strong": "#7C3AED",  # dunkleres Violett für Flächen mit weißer Schrift
        "accent": "#EC4899",    # Pink: Verläufe und Hervorhebungen
        # Status
        "success": "#22C55E",   # Grün: Erfolg, Fortschritt
        "warning": "#F59E0B",   # Orange: Hinweise
        "danger": "#F43F5E",    # Rot: Schulden, Fehler, Löschen
        "info": "#38BDF8",      # Hellblau: neutrale Infos
        # Flächen und Text
        "bg": "#0F1020",        # Seitenhintergrund
        "surface": "#1C1D3A",   # Karten, Eingabefelder
        "border": "#2E2F55",    # Rahmen, Balken-Hintergrund
        "text": "#F4F4FF",      # Haupttext
        "muted": "#A5A6D6",     # Nebentext, Beschriftungen
    },
    # Hell: gleiche Farbfamilien, aber dunklere Töne, damit sie auf Weiß genug Kontrast haben
    "light": {
        "primary": "#7C3AED",
        "primary_strong": "#6D28D9",
        "accent": "#DB2777",
        "success": "#16A34A",
        "warning": "#D97706",
        "danger": "#E11D48",
        "info": "#0284C7",
        "bg": "#F6F6FB",
        "surface": "#FFFFFF",
        "border": "#DCDCEC",
        "text": "#1B1C3A",
        "muted": "#5D5E86",
    },
}
COLORS = PALETTES["dark"]  # Standard, falls keine Variante angegeben ist

# Feste Farbe pro Vermögenskategorie, damit Diagramm, Liste und Karten zusammenpassen.
CATEGORY_COLORS = {
    "Bankkonto": "#38BDF8",
    "Depot": "#22C55E",
    "Krypto": "#F59E0B",
    "Sammelkarten": "#EC4899",
    "Sneaker": "#8B5CF6",
    "Kleidung": "#14B8A6",
    "Collectibles": "#F97316",
    "Auto": "#64748B",
}
# Kategoriefarben sind mittlere Töne und funktionieren auf hellem und dunklem Grund.
DEBT_COLOR = COLORS["danger"]

# --- Schrift ----------------------------------------------------------------
FONT_FAMILY = "Poppins"
FONT_URL = "https://fonts.googleapis.com/css2?family=Poppins:wght@400;600;800&display=swap"
FONT_SIZES = {
    "xs": "0.75rem",    # Abzeichen-Beschreibung
    "sm": "0.85rem",    # Beschriftungen, Zusatzinfos
    "md": "1rem",       # Fließtext
    "lg": "1.15rem",    # kleine Kennzahlen
    "xl": "1.9rem",     # große Kennzahlen
    "2xl": "2.2rem",    # Seitentitel
    "display": "clamp(2.2rem, 8vw, 3.4rem)",  # Nettovermögen im Dashboard, wächst mit der Breite
}
FONT_WEIGHTS = {"regular": "400", "semibold": "600", "bold": "800"}

# --- Abstände (4er-Raster) ----------------------------------------------------
SPACING = {
    "1": "0.25rem",  # 4 px
    "2": "0.5rem",   # 8 px
    "3": "0.75rem",  # 12 px
    "4": "1rem",     # 16 px
    "5": "1.5rem",   # 24 px
    "6": "2rem",     # 32 px
}

# --- Eckenradien --------------------------------------------------------------
RADII = {
    "sm": "0.625rem",  # 10 px: kleine Elemente
    "md": "0.875rem",  # 14 px: Listeneinträge, Buttons, Eingabefelder
    "lg": "1.25rem",   # 20 px: Karten
    "xl": "1.5rem",    # 24 px: Kopfbereich
    "pill": "999px",   # Balken, Chips
}

# --- Schatten (auf hellem Grund deutlich sanfter) -------------------------------
SHADOWS = {
    "dark": {
        "card": "0 4px 16px rgba(0, 0, 0, 0.25)",
        "glow": "0 0 18px rgba(139, 92, 246, 0.35)",   # primary mit Transparenz
        "hero": "0 10px 40px rgba(139, 92, 246, 0.35)",
    },
    "light": {
        "card": "0 4px 16px rgba(27, 28, 58, 0.07)",
        "glow": "0 0 14px rgba(124, 58, 237, 0.22)",
        "hero": "0 10px 32px rgba(124, 58, 237, 0.25)",
    },
}


def colors(mode="dark"):
    """Die Farbpalette einer Variante ("dark" oder "light")."""
    return PALETTES[mode]


def darken(hex_color, amount):
    """Mischt eine Farbe mit Schwarz. amount=0.25 heißt: 25 % dunkler."""
    channels = [int(hex_color[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(c * (1 - amount)):02X}" for c in channels)


def hero_stops(mode="dark"):
    """Die Farben des Verlaufs im Kopfbereich, auf denen weiße Schrift steht.

    Früher lief der Verlauf bis Orange (warning). Weiß auf Orange hat aber nur etwa 2 : 1
    Kontrast und ist schlecht lesbar. Jetzt geht er von kräftigem Violett zu dunklem Pink;
    tests/test_theme.py prüft, dass weiße Schrift auf jeder Stufe mindestens 4,5 : 1 hat.
    """
    c = PALETTES[mode]
    return [c["primary_strong"], darken(c["accent"], 0.25)]


def gradients(mode="dark"):
    """Verläufe, gebaut aus den Farben der jeweiligen Variante."""
    c = PALETTES[mode]
    start, end = hero_stops(mode)
    return {
        "hero": f"linear-gradient(135deg, {start} 0%, {end} 100%)",
        "progress": f"linear-gradient(90deg, {c['success']}, {c['primary']}, {c['accent']})",
    }


def css_variables(mode="dark"):
    """Erzeugt aus den Tokens einen CSS-Block mit Variablen, z. B. --color-primary: #8B5CF6;

    mode wählt die Farbpalette. Das Stylesheet bleibt in beiden Varianten dasselbe,
    nur die Werte der Variablen ändern sich.
    """
    groups = {
        "color": {name.replace("_", "-"): value for name, value in PALETTES[mode].items()},
        "font-size": FONT_SIZES,
        "font-weight": FONT_WEIGHTS,
        "space": SPACING,
        "radius": RADII,
        "shadow": SHADOWS[mode],
        "gradient": gradients(mode),
    }
    lines = [f"    --{prefix}-{name}: {value};" for prefix, tokens in groups.items()
             for name, value in tokens.items()]
    lines.append(f"    --font-family: '{FONT_FAMILY}', sans-serif;")
    return ":root {\n" + "\n".join(lines) + "\n}"
