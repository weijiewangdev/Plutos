"""Tests für das Designsystem: theme.py, .streamlit/config.toml und styles/app.css
dürfen nicht auseinanderlaufen."""

import re
import tomllib
from pathlib import Path

import pytest

import logic
import theme

ROOT = Path(__file__).parent.parent
CONFIG = tomllib.loads((ROOT / ".streamlit" / "config.toml").read_text(encoding="utf-8"))["theme"]
CSS = (ROOT / "styles" / "app.css").read_text(encoding="utf-8")
MODES = ["dark", "light"]


def test_config_toml_shared_values():
    expected = {
        "font": f"{theme.FONT_FAMILY}:{theme.FONT_URL}",
        "headingFont": f"{theme.FONT_FAMILY}:{theme.FONT_URL}",
        "baseRadius": theme.RADII["md"],
        "buttonRadius": theme.RADII["md"],
    }
    for key, value in expected.items():
        assert CONFIG[key] == value, f"config.toml: {key} sollte {value} sein"


@pytest.mark.parametrize("mode", MODES)
def test_config_toml_matches_palette(mode):
    c = theme.colors(mode)
    expected = {
        "primaryColor": c["primary"],
        "backgroundColor": c["bg"],
        "secondaryBackgroundColor": c["surface"],
        "textColor": c["text"],
        "borderColor": c["border"],
        "greenColor": c["success"],
        "orangeColor": c["warning"],
        "redColor": c["danger"],
        "blueColor": c["info"],
        "violetColor": c["primary"],
    }
    for key, value in expected.items():
        assert CONFIG[mode][key] == value, f"config.toml [theme.{mode}]: {key} sollte {value} sein"


@pytest.mark.parametrize("mode", MODES)
def test_css_uses_only_defined_variables(mode):
    defined = set(re.findall(r"--([\w-]+):", theme.css_variables(mode)))
    used = set(re.findall(r"var\(--([\w-]+)\)", CSS))
    used -= {"c", "tone", "circ"}  # werden pro Eintrag, Karte bzw. Ring im HTML gesetzt
    assert used <= defined, f"Nicht definierte Variablen: {used - defined}"


def test_both_palettes_have_the_same_colors():
    assert set(theme.PALETTES["dark"]) == set(theme.PALETTES["light"])


def contrast(color_a, color_b):
    """Kontrastverhältnis nach WCAG: 1 (gleich) bis 21 (Schwarz auf Weiß)."""
    def luminance(hex_color):
        channels = [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        r, g, b = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
        return 0.2126 * r + 0.7152 * g + 0.0722 * b
    lighter, darker = sorted([luminance(color_a), luminance(color_b)], reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


@pytest.mark.parametrize("mode", MODES)
def test_text_is_readable(mode):
    """WCAG AA verlangt 4,5 : 1 für normalen Text. Für den Haupttext wollen wir sogar 7 : 1."""
    c = theme.colors(mode)
    for background in ("bg", "surface"):
        assert contrast(c["text"], c[background]) >= 7
        assert contrast(c["muted"], c[background]) >= 4.5
    assert contrast("#FFFFFF", c["primary_strong"]) >= 4.5  # weiße Schrift in Chat-Blasen


@pytest.mark.parametrize("mode", MODES)
def test_white_text_on_hero_gradient_is_readable(mode):
    """Auf dem Kopfbereich steht weiße Schrift, also muss jede Farbe des Verlaufs dunkel genug sein."""
    for stop in theme.hero_stops(mode):
        assert contrast("#FFFFFF", stop) >= 4.5, f"Weiß auf {stop} ist zu schwach"


def test_css_has_no_hardcoded_colors():
    assert not re.findall(r"#[0-9A-Fa-f]{3,8}\b", CSS), "Farben gehören nach theme.py"


def test_every_category_has_a_color():
    assert set(theme.CATEGORY_COLORS) == set(logic.CATEGORIES)


def test_category_colors_are_distinct_from_debt_color():
    colors = list(theme.CATEGORY_COLORS.values())
    assert len(set(colors)) == len(colors)
    # Schulden sollen nie wie eine Vermögenskategorie aussehen, in keiner Variante
    for mode in MODES:
        assert theme.colors(mode)["danger"] not in colors
