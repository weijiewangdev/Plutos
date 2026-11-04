"""Tests für das Designsystem: theme.py, .streamlit/config.toml und styles/app.css
dürfen nicht auseinanderlaufen."""

import re
import tomllib
from pathlib import Path

import logic
import theme

ROOT = Path(__file__).parent.parent
CONFIG = tomllib.loads((ROOT / ".streamlit" / "config.toml").read_text(encoding="utf-8"))["theme"]
CSS = (ROOT / "styles" / "app.css").read_text(encoding="utf-8")


def test_config_toml_matches_theme():
    c = theme.COLORS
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
        "font": f"{theme.FONT_FAMILY}:{theme.FONT_URL}",
        "headingFont": f"{theme.FONT_FAMILY}:{theme.FONT_URL}",
        "baseRadius": theme.RADII["md"],
        "buttonRadius": theme.RADII["md"],
    }
    for key, value in expected.items():
        assert CONFIG[key] == value, f"config.toml: {key} sollte {value} sein"


def test_css_uses_only_defined_variables():
    defined = set(re.findall(r"--([\w-]+):", theme.css_variables()))
    used = set(re.findall(r"var\(--([\w-]+)\)", CSS))
    used -= {"c", "tone", "circ"}  # werden pro Eintrag, Karte bzw. Ring im HTML gesetzt
    assert used <= defined, f"Nicht definierte Variablen: {used - defined}"


def test_css_has_no_hardcoded_colors():
    assert not re.findall(r"#[0-9A-Fa-f]{3,8}\b", CSS), "Farben gehören nach theme.py"


def test_every_category_has_a_color():
    assert set(theme.CATEGORY_COLORS) == set(logic.CATEGORIES)


def test_category_colors_are_distinct_from_debt_color():
    colors = list(theme.CATEGORY_COLORS.values())
    assert len(set(colors)) == len(colors)
    assert theme.DEBT_COLOR not in colors  # Schulden sollen nie wie eine Vermögenskategorie aussehen
