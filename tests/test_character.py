"""Tests für die Figur und die Karte zum Jahresrückblick."""

import re
import xml.etree.ElementTree as ET
from datetime import date
from itertools import product

import pytest

import character
import logic
import recap_card

SIX_MONTHS = [{"day": date(2026, m, 1), "amount": 123.0} for m in range(1, 7)]


def test_resolve_replaces_unknown_values():
    figure = character.resolve({"hair": "irokese", "skin": "oliv", "name": "  " + "x" * 50, "boese": 1}, [])
    assert figure["hair"] == "kurz" and figure["skin"] == "oliv"
    assert len(figure["name"]) == character.NAME_MAX
    assert set(figure) == set(character.DEFAULT)
    assert character.resolve(None, []) == {**character.DEFAULT, "pet": "keins"}


def test_pet_must_be_earned():
    assert character.resolve({"pet": "drache"}, SIX_MONTHS)["pet"] == "hund"     # Drache erst ab 12
    assert character.resolve({"pet": "auto"}, SIX_MONTHS)["pet"] == "hund"       # das neueste
    assert character.resolve({"pet": "hamster"}, SIX_MONTHS)["pet"] == "hamster"
    assert character.resolve({"pet": "keins"}, SIX_MONTHS)["pet"] == "keins"


def test_every_marked_part_can_be_chosen():
    """Ein Tippfehler in FIGURE würde ein Teil für immer unsichtbar machen."""
    options = {**character.CHOICES, "pet": {pet[0] for pet in logic.PETS}}
    marks = re.findall(r'data-(?:not-)?part="(\w+):(\w+)"', character.FIGURE)
    for field, value in marks:
        assert value in options[field], f"{field}:{value}"
    assert {value for field, value in marks if field == "pet"} == options["pet"]


@pytest.mark.parametrize("hair, extra", list(product(character.HAIRS, character.EXTRAS)))
def test_figure_svg_is_static_and_complete(hair, extra):
    figure = {**character.DEFAULT, "hair": hair, "extra": extra, "pet": "katze"}
    root = ET.fromstring(character.figure_svg(figure, level=7, age=70))

    def check(element, inherited=False):
        filled = inherited or element.get("fill") is not None
        assert "class" not in element.attrib and not any(k.startswith("data-") for k in element.attrib)
        assert element.tag != "rect" or filled                  # sonst wäre das Kästchen schwarz
        for child in element:
            check(child, filled)
    check(root)


def make_card(show_amounts, name="Alex", level_value=13_040):
    recap = logic.year_recap(2026, date(2026, 12, 24), SIX_MONTHS, [])
    figure = character.resolve({"name": name}, SIX_MONTHS)
    return recap_card.card_svg(recap, figure, logic.get_level(level_value), show_amounts)


def test_card_hides_money_by_default():
    """Weder Betrag noch Level dürfen auf der Karte stehen, auch nicht über die Krone."""
    card = make_card(False, level_value=500_000)
    ET.fromstring(card)                                        # gültiges XML
    assert "€" not in card and "738" not in card and "123" not in card and "Level 7" not in card
    assert card == make_card(False, level_value=0)             # das Vermögen ändert nichts am Bild
    assert "6 von 12" in card


def test_card_shows_money_on_request():
    card = make_card(True)
    assert "738 €" in card and "Level 4" in card


def test_card_escapes_the_name():
    card = make_card(False, name="<script>&")
    assert "<script" not in card and "&lt;script&gt;&amp;" in card
    ET.fromstring(card)


def test_card_for_a_year_without_savings():
    """Nur Entnahmen: kein "bester Monat", keine Division durch 0."""
    savings = [{"day": date(2026, 3, 1), "amount": -80.0}]
    recap = logic.year_recap(2026, date(2026, 4, 1), savings, [])
    figure = character.resolve(None, savings)
    for show_amounts in (False, True):
        card = recap_card.card_svg(recap, figure, logic.get_level(0), show_amounts)
        ET.fromstring(card)
        assert "gespart" not in card and not re.search(r'\bnan\b', card)
