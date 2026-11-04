"""Designsystem: alle Farben, Schriften, Abstände, Radien und Schatten an einer Stelle.

- styles/app.css benutzt diese Werte als CSS-Variablen (z. B. var(--color-primary)).
  app.py erzeugt die Variablen mit css_variables() und bindet sie zusammen mit der CSS-Datei ein.
- Plotly-Diagramme lesen die Python-Werte direkt, weil sie kein CSS verstehen.
- .streamlit/config.toml färbt Streamlits eigene Bausteine (Buttons, Eingabefelder).
  TOML kann kein Python einbinden, deshalb prüft tests/test_theme.py, dass die Werte dort
  mit dieser Datei übereinstimmen.
"""

# --- Farben -----------------------------------------------------------------
COLORS = {
    # Marke
    "primary": "#8B5CF6",   # Violett: Buttons, Fokus, aktive Tabs, freigeschaltete Abzeichen
    "accent": "#EC4899",    # Pink: Verläufe und Hervorhebungen
    # Status
    "success": "#22C55E",   # Grün: Erfolg, Fortschritt
    "warning": "#F59E0B",   # Orange: Hinweise
    "danger": "#F43F5E",    # Rot: Schulden, Fehler, Löschen
    "info": "#38BDF8",      # Hellblau: neutrale Infos
    # Flächen und Text (dunkles Grundthema)
    "bg": "#0F1020",        # Seitenhintergrund
    "surface": "#1C1D3A",   # Karten, Eingabefelder
    "border": "#2E2F55",    # Rahmen, Balken-Hintergrund
    "text": "#F4F4FF",      # Haupttext
    "muted": "#A5A6D6",     # Nebentext, Beschriftungen
}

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

# --- Schatten -----------------------------------------------------------------
SHADOWS = {
    "card": "0 4px 16px rgba(0, 0, 0, 0.25)",
    "glow": "0 0 18px rgba(139, 92, 246, 0.35)",   # primary mit Transparenz
    "hero": "0 10px 40px rgba(139, 92, 246, 0.35)",
}

# --- Verläufe -----------------------------------------------------------------
GRADIENTS = {
    "hero": f"linear-gradient(135deg, {COLORS['primary']} 0%, {COLORS['accent']} 55%, {COLORS['warning']} 100%)",
    "progress": f"linear-gradient(90deg, {COLORS['success']}, {COLORS['primary']}, {COLORS['accent']})",
}


def css_variables():
    """Erzeugt aus den Tokens einen CSS-Block mit Variablen, z. B. --color-primary: #8B5CF6;"""
    groups = {
        "color": COLORS,
        "font-size": FONT_SIZES,
        "font-weight": FONT_WEIGHTS,
        "space": SPACING,
        "radius": RADII,
        "shadow": SHADOWS,
        "gradient": GRADIENTS,
    }
    lines = [f"    --{prefix}-{name}: {value};" for prefix, tokens in groups.items()
             for name, value in tokens.items()]
    lines.append(f"    --font-family: '{FONT_FAMILY}', sans-serif;")
    return ":root {\n" + "\n".join(lines) + "\n}"
