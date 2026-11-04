"""Tests für die Rechenlogik. Starten mit:  python -m pytest"""

from datetime import date

import logic

ASSETS = [
    {"name": "ETF", "category": "Depot", "value": 3200.0},
    {"name": "Giro", "category": "Bankkonto", "value": 1500.0},
    {"name": "Sneaker", "category": "Sneaker", "value": 300.0},
]
DEBTS = [
    {"name": "Handy", "category": "Ratenkauf", "amount": 600.0},
    {"name": "Dispo", "category": "Dispo", "amount": 400.0},
]


def test_format_eur():
    assert logic.format_eur(1234.5) == "1.234,50 €"
    assert logic.format_eur(0) == "0,00 €"
    assert logic.format_eur(-1234.5) == "-1.234,50 €"


def test_totals():
    assert logic.total_assets(ASSETS) == 5000.0
    assert logic.total_debts(DEBTS) == 1000.0
    assert logic.net_worth(ASSETS, DEBTS) == 4000.0
    assert logic.net_worth(ASSETS, []) == 5000.0


def test_net_worth_can_be_negative():
    assert logic.net_worth([{"name": "Giro", "category": "Bankkonto", "value": 100.0}], DEBTS) == -900.0


def test_totals_by_category():
    assets = ASSETS + [{"name": "ETF 2", "category": "Depot", "value": 800.0}]
    assert logic.totals_by_category(assets) == {"Depot": 4000.0, "Bankkonto": 1500.0, "Sneaker": 300.0}


def test_months_to_goal():
    assert logic.months_to_goal(1000, 10000, 200) == 45      # 9000 / 200 = 45 genau
    assert logic.months_to_goal(5120, 12000, 250) == 28      # 27,52 -> aufrunden
    assert logic.months_to_goal(12000, 10000, 200) == 0      # schon erreicht
    assert logic.months_to_goal(0, 10000, 0) is None         # nie erreichbar
    assert logic.months_to_goal(-1000, 1000, 500) == 4       # Schulden verlängern die Dauer


def test_required_monthly_rate():
    assert logic.required_monthly_rate(5120, 12000, 12) == 573.34  # 573,333 -> auf Cent aufrunden
    assert logic.required_monthly_rate(0, 1200, 12) == 100.0
    assert logic.required_monthly_rate(2000, 1000, 12) == 0.0
    assert logic.required_monthly_rate(0, 1000, 0) is None


def test_goal_progress_is_clamped():
    assert logic.goal_progress(500, 1000) == 0.5
    assert logic.goal_progress(2000, 1000) == 1.0
    assert logic.goal_progress(-500, 1000) == 0.0


def test_net_worth_change():
    assert logic.net_worth_change(4500, 4000) == {"diff": 500, "percent": 0.125}
    assert logic.net_worth_change(3000, 4000)["diff"] == -1000
    assert logic.net_worth_change(3000, 4000)["percent"] == -0.25
    # Kein Prozentwert bei Startwert 0 oder negativ, das wäre irreführend
    assert logic.net_worth_change(500, 0)["percent"] is None
    assert logic.net_worth_change(500, -500)["percent"] is None


def test_format_day():
    assert logic.format_day(date(2026, 11, 3)) == "3. November 2026"


def test_target_month():
    assert logic.target_month(0, date(2026, 11, 4)) == "November 2026"
    assert logic.target_month(2, date(2026, 11, 4)) == "Januar 2027"
    assert logic.target_month(28, date(2026, 11, 4)) == "März 2029"


def test_get_level():
    assert logic.get_level(0)["number"] == 1
    assert logic.get_level(7500)["number"] == 3
    assert logic.get_level(7500)["progress"] == 0.5
    top = logic.get_level(1_000_000)
    assert top["next_threshold"] is None and top["progress"] == 1.0


def test_get_level_negative_net_worth():
    level = logic.get_level(-2000)
    assert level["number"] == 1
    assert level["progress"] == 0.0


def test_badges_use_net_worth():
    goal = {"name": "Ziel", "target": 8000.0, "monthly_rate": 100.0}
    unlocked = {title for _, title, _, ok in logic.get_badges(ASSETS, [], goal) if ok}
    assert "Halbzeit" in unlocked            # 5000 / 8000 = 62,5 %
    big_debt = [{"name": "Kredit", "category": "Kredit", "amount": 2000.0}]
    unlocked = {title for _, title, _, ok in logic.get_badges(ASSETS, big_debt, goal) if ok}
    assert "Halbzeit" not in unlocked        # 3000 / 8000 = 37,5 %
