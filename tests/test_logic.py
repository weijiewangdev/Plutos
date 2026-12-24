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


def test_needs_onboarding():
    goal = {"name": "Auto", "target": 5000, "monthly_rate": 100}
    assert logic.needs_onboarding([], [], None, done=False) is True       # ganz neu
    assert logic.needs_onboarding([], [], None, done=True) is False       # schon durchlaufen/übersprungen
    assert logic.needs_onboarding([{"value": 1}], [], None, done=False) is False  # hat schon Daten
    assert logic.needs_onboarding([], [], goal, done=False) is False


def test_goal_milestones():
    milestones = logic.goal_milestones(6_000, 12_000)
    assert [(m["percent"], m["amount"], m["reached"]) for m in milestones] == [
        (0.25, 3_000, True), (0.5, 6_000, True), (0.75, 9_000, False),  # genau 50 % zählt als erreicht
    ]


def test_months_saved():
    # 7.000 € fehlen: mit 250 € 28 Monate, mit 350 € 20 Monate -> 8 Monate früher
    assert logic.months_saved(5_000, 12_000, 250, 350) == 8
    assert logic.months_saved(5_000, 12_000, 350, 250) == -8  # weniger sparen dauert länger
    assert logic.months_saved(5_000, 12_000, 0, 250) is None  # mit 0 € nie am Ziel
    assert logic.months_saved(12_000, 12_000, 250, 500) == 0  # schon erreicht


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


def test_get_level_names_next_level():
    level = logic.get_level(4500)
    assert level["threshold"] == 1000
    assert (level["next_name"], level["next_emoji"]) == ("Budget-Boss", "💼")
    assert logic.get_level(1_000_000)["next_name"] is None


def unlocked_keys(assets, debts, goal):
    return {b["key"] for b in logic.get_badges(assets, debts, goal) if b["unlocked"]}


def test_savings_total_ignores_things_you_bought():
    assert logic.savings_total(ASSETS, []) == 4700.0          # ohne die Sneaker
    assert logic.savings_total(ASSETS, DEBTS) == 3700.0
    assert logic.savings_total([], DEBTS) == -1000.0


def test_buying_sneakers_never_gives_a_reward():
    goal = {"name": "Ziel", "target": 9_400.0, "monthly_rate": 100.0}   # vorher genau 50 %
    # 300 € vom Girokonto für neue Sneaker ausgegeben: Nettovermögen gleich, Spargeld kleiner
    after = [{**a, "value": a["value"] - 300} if a["name"] == "Giro" else a for a in ASSETS]
    after.append({"name": "Neue Sneaker", "category": "Sneaker", "value": 300.0})
    assert logic.net_worth(after, []) == logic.net_worth(ASSETS, [])
    assert logic.savings_total(after, []) == logic.savings_total(ASSETS, []) - 300
    assert unlocked_keys(after, [], goal) < unlocked_keys(ASSETS, [], goal)
    # Nur etwas Teures einzutragen bringt weder Spargeld noch ein zusätzliches Abzeichen
    car = ASSETS + [{"name": "Auto", "category": "Auto", "value": 50_000.0}]
    assert logic.savings_total(car, []) == logic.savings_total(ASSETS, [])
    assert unlocked_keys(car, [], goal) == unlocked_keys(ASSETS, [], goal)


def test_emergency_fund_and_month_goal_badges():
    goal = {"name": "Ziel", "target": 8000.0, "monthly_rate": 100.0}
    assert "emergency_fund" in unlocked_keys(ASSETS, [], None)
    assert "emergency_fund" not in unlocked_keys([{"category": "Depot", "value": 5000.0}], [], None)

    def month_goal(goal, *entries):
        badges = logic.get_badges([], [], goal, savings=entries)
        return next(b["unlocked"] for b in badges if b["key"] == "month_goal")
    assert month_goal(goal, saving(date(2026, 10, 1), 60), saving(date(2026, 10, 9), 40))
    assert not month_goal(goal, saving(date(2026, 10, 1), 100), saving(date(2026, 10, 9), -1))
    assert not month_goal({**goal, "monthly_rate": 0}, saving(date(2026, 10, 1), 100))
    assert not month_goal(None, saving(date(2026, 10, 1), 100))


def test_badges_use_savings_total():
    goal = {"name": "Ziel", "target": 8000.0, "monthly_rate": 100.0}
    assert "halfway" in unlocked_keys(ASSETS, [], goal)           # 4700 / 8000 = 58,75 %
    big_debt = [{"name": "Kredit", "category": "Kredit", "amount": 2000.0}]
    assert "halfway" not in unlocked_keys(ASSETS, big_debt, goal)  # 2700 / 8000 = 33,75 %


def test_every_badge_has_text_and_hint():
    badges = logic.get_badges([], [], None)
    assert len({b["key"] for b in badges}) == len(badges)  # Keys eindeutig
    for b in badges:
        assert b["title"] and b["desc"] and b["hint"] and b["unlocked"] is False


def test_find_new_achievements():
    seen = {"level": 2, "badges": {"first_step"}}
    assert logic.find_new_achievements(2, ["first_step"], seen) == {"level": None, "badges": []}
    assert logic.find_new_achievements(3, ["first_step", "goal_set"], seen) == {"level": 3, "badges": ["goal_set"]}


def test_find_new_achievements_first_start_celebrates_nothing():
    assert logic.find_new_achievements(5, ["first_step", "halfway"], None) == {"level": None, "badges": []}


def test_level_drop_and_rise_is_not_celebrated_twice():
    seen = {"level": 3, "badges": set()}   # Rekord war Level 3
    assert logic.find_new_achievements(2, [], seen)["level"] is None  # durch Schulden gefallen
    assert logic.find_new_achievements(3, [], seen)["level"] is None  # wieder auf 3: kein neuer Rekord


def test_every_category_belongs_to_exactly_one_room():
    # Sonst fehlte ein Vermögenswert im Pixel-Zimmer oder würde doppelt gezählt.
    in_rooms = [c for room in logic.ROOMS.values() for c in room["categories"]]
    assert sorted(in_rooms) == sorted(logic.CATEGORIES)


def test_room_totals():
    totals = logic.room_totals(ASSETS)
    assert totals["pc"] == {"total": 3200.0, "count": 1}
    assert totals["truhe"] == {"total": 1500.0, "count": 1}
    assert totals["schrank"] == {"total": 300.0, "count": 1}
    assert totals["garage"] == {"total": 0, "count": 0}
    assert sum(r["total"] for r in totals.values()) == logic.total_assets(ASSETS)


def saving(day, amount):
    return {"day": day, "amount": amount}


def test_month_helpers():
    assert logic.month_key(date(2026, 3, 9)) == "2026-03"
    assert logic.previous_month("2026-01") == "2025-12"
    assert logic.last_months(date(2026, 2, 15), 3) == ["2025-12", "2026-01", "2026-02"]


def test_savings_by_month_splits_in_and_out():
    months = logic.savings_by_month([
        saving(date(2026, 11, 1), 400), saving(date(2026, 11, 20), -150), saving(date(2026, 10, 5), 100)])
    assert months["2026-11"] == {"in": 400, "out": 150, "net": 250}
    assert months["2026-10"] == {"in": 100, "out": 0, "net": 100}


def test_streak_counts_months_in_a_row():
    today = date(2026, 11, 17)
    entries = [saving(date(2026, 11, 2), 50), saving(date(2026, 10, 2), 50),
               saving(date(2026, 9, 2), 50), saving(date(2026, 7, 2), 50)]  # August fehlt
    assert logic.saving_streak(entries, today) == {"months": 3, "this_month": True}


def test_streak_not_broken_while_month_is_running():
    today = date(2026, 11, 3)
    entries = [saving(date(2026, 10, 2), 50), saving(date(2026, 9, 2), 50)]
    assert logic.saving_streak(entries, today) == {"months": 2, "this_month": False}


def test_month_in_minus_breaks_streak():
    today = date(2026, 11, 17)
    entries = [saving(date(2026, 11, 2), 50), saving(date(2026, 10, 2), 50),
               saving(date(2026, 10, 9), -80), saving(date(2026, 9, 2), 50)]
    assert logic.saving_streak(entries, today)["months"] == 1
    assert logic.saving_streak([], today) == {"months": 0, "this_month": False}


def test_streak_badge():
    keys = {b["key"] for b in logic.get_badges([], [], None, streak_months=3) if b["unlocked"]}
    assert "streak" in keys


def test_month_label():
    assert logic.month_label("2026-03") == "März 2026"
    assert logic.month_label("2026-03", short=True) == "Mär"


HISTORY = [{"day": date(2026, 5, 1), "value": 1000.0}, {"day": date(2026, 10, 20), "value": 3000.0},
           {"day": date(2026, 11, 10), "value": 2500.0}, {"day": date(2026, 11, 17), "value": 2800.0}]


def test_history_in_range():
    today = date(2026, 11, 17)
    assert len(logic.history_in_range(HISTORY, today, None)) == 4
    # 30 Tage mit heute: ab 19. Oktober
    assert [p["day"].day for p in logic.history_in_range(HISTORY, today, 30)] == [20, 10, 17]
    assert logic.history_in_range(HISTORY, today, 7) == HISTORY[3:]  # 11. bis 17. November


def test_history_summary():
    summary = logic.history_summary(HISTORY)
    assert summary["change"] == {"diff": 1800.0, "percent": 1.8}
    assert summary["high"] == {"day": date(2026, 10, 20), "value": 3000.0}
    assert summary["days"] == 200
    assert logic.history_summary(HISTORY[:1]) is None
    assert logic.history_summary([]) is None


def test_months_until():
    today = date(2026, 11, 17)
    assert logic.months_until(today, date(2027, 11, 1)) == 12
    assert logic.months_until(today, date(2026, 12, 31)) == 1
    assert logic.months_until(today, date(2026, 10, 1)) == 0   # schon vorbei


def test_goal_plan_behind_schedule():
    # 8.890 € fehlen, 20 Monate Zeit: 444,50 € nötig, mit 400 € braucht man 23 Monate
    plan = logic.goal_plan(21_110, 30_000, 400, date(2028, 7, 1), date(2026, 11, 17))
    assert plan == {"months_left": 20, "needed_rate": 444.5, "on_track": False, "months_late": 3}


def test_goal_plan_on_track_reached_and_past():
    today = date(2026, 11, 17)
    on_track = logic.goal_plan(21_110, 30_000, 500, date(2028, 7, 1), today)
    assert on_track["on_track"] and on_track["months_late"] == 0
    reached = logic.goal_plan(31_000, 30_000, 0, date(2026, 12, 1), today)
    assert reached["on_track"] and reached["needed_rate"] == 0.0
    past = logic.goal_plan(1_000, 30_000, 400, date(2026, 9, 1), today)
    assert past["months_left"] == 0 and past["needed_rate"] is None and not past["on_track"]
    never = logic.goal_plan(1_000, 30_000, 0, date(2028, 9, 1), today)
    assert never["months_late"] is None and not never["on_track"]


def test_average_monthly_saving():
    today = date(2026, 11, 17)
    entries = [saving(date(2026, 11, 2), 999),                    # laufender Monat zählt nicht
               saving(date(2026, 10, 2), 400), saving(date(2026, 9, 2), 300),
               saving(date(2026, 9, 20), -100)]                   # August: nichts
    assert logic.average_monthly_saving(entries, today) == 200.0  # (400 + 200 + 0) / 3
    assert logic.average_monthly_saving(entries[:1], today) is None


def test_month_start():
    assert logic.month_start(date(2026, 11, 17), 2) == date(2027, 1, 1)
    assert logic.month_start(date(2026, 1, 5), -1) == date(2025, 12, 1)
    assert logic.month_start(date(2026, 3, 31), 0) == date(2026, 3, 1)


def test_room_upgrades():
    assert logic.room_upgrades(1) == {"unlocked": [], "next": (2, "🖼️", "Kurs-Poster")}
    four = logic.room_upgrades(4)
    assert [u[0] for u in four["unlocked"]] == [2, 3, 4] and four["next"][0] == 5
    assert logic.room_upgrades(7)["next"] is None
    # jedes Level ab 2 bringt genau ein Teil, und es gibt so viele Level wie in LEVELS
    assert [u[0] for u in logic.ROOM_UPGRADES] == list(range(2, len(logic.LEVELS) + 1))


def test_new_room_upgrades():
    assert [u[2] for u in logic.new_room_upgrades(2, 4)] == ["Zimmerpflanze", "Teppich"]
    assert logic.new_room_upgrades(4, 4) == []
    assert logic.new_room_upgrades(5, 3) == []   # Abstieg feiert nichts
