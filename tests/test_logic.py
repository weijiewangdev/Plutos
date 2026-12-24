"""Tests für die Rechenlogik. Starten mit:  python -m pytest"""

import math
from datetime import date

import pytest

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


# --- Zeitreise ---------------------------------------------------------------

def test_format_eur_without_cents():
    assert logic.format_eur(1234.5, 0) == "1.234 €"
    assert logic.format_eur(-1234567.8, 0) == "-1.234.568 €"


def test_monthly_factor_gives_exactly_the_annual_return():
    assert round(logic.monthly_factor(5) ** 12, 10) == 1.05
    assert logic.monthly_factor(0) == 1


def test_future_without_return_is_just_saving():
    points = logic.simulate_future(ASSETS, DEBTS, 100, 0, 24)
    assert len(points) == 25
    assert points[0]["total"] == logic.savings_total(ASSETS, DEBTS) == 3700.0
    assert points[24]["total"] == 3700.0 + 2400
    assert points[24]["gains"] == 0


def test_only_the_depot_earns_a_return():
    end = logic.simulate_future(ASSETS, DEBTS, 0, 10, 12)[-1]
    assert round(end["depot"], 2) == 3520.0      # 3.200 € + 10 %
    assert end["bank"] == 1500.0
    assert round(end["total"], 2) == 4020.0      # Schulden bleiben gleich, Sneaker zählen nicht
    assert round(end["gains"], 2) == 320.0


def test_saving_into_bank_account_earns_nothing():
    in_bank = logic.simulate_future([], [], 100, 5, 120, into_depot=False)[-1]
    in_depot = logic.simulate_future([], [], 100, 5, 120, into_depot=True)[-1]
    assert in_bank["total"] == 12000
    assert in_depot["total"] > in_bank["total"]
    # Gegenprobe mit der Formel für regelmäßige Raten: Rate · (q^n − 1) / (q − 1)
    q = logic.monthly_factor(5)
    assert round(in_depot["total"], 6) == round(100 * (q ** 120 - 1) / (q - 1), 6)


def test_future_agrees_with_goal_without_return():
    """Ohne Rendite müssen Zeitreise und Sparziel auf denselben Monat kommen."""
    points = logic.simulate_future(ASSETS, DEBTS, 150, 0, 480)
    saved = logic.savings_total(ASSETS, DEBTS)
    assert logic.first_month_reaching(points, 10000) == logic.months_to_goal(saved, 10000, 150)


def test_first_month_reaching():
    points = logic.simulate_future([], [], 100, 0, 12)
    assert logic.first_month_reaching(points, 0) == 0
    assert logic.first_month_reaching(points, 250) == 3
    assert logic.first_month_reaching(points, 5000) is None


def test_future_levels_lists_only_new_levels():
    points = logic.simulate_future(ASSETS, DEBTS, 500, 0, 480)
    now = logic.get_level(points[0]["total"])["number"]
    arrivals = logic.future_levels(points)
    assert [number for number, _ in arrivals] == list(range(now + 1, len(logic.LEVELS) + 1))
    for number, month in arrivals:
        assert logic.get_level(points[month]["total"])["number"] >= number
        assert logic.get_level(points[month - 1]["total"])["number"] < number


def test_future_assets_replaces_only_money():
    point = logic.simulate_future(ASSETS, DEBTS, 100, 5, 12)[-1]
    by_category = logic.totals_by_category(logic.future_assets(ASSETS, point))
    assert by_category == {"Sneaker": 300.0, "Depot": point["depot"], "Bankkonto": 1500.0}


def test_purchasing_power():
    assert round(logic.purchasing_power(1020, 2, 12), 6) == 1000
    assert logic.purchasing_power(1000, 0, 120) == 1000


def test_cost_of_waiting():
    without_return = logic.cost_of_waiting([], [], 100, 0, 240, 60)
    assert without_return["less"] == without_return["own"] == 6000
    assert without_return["growth"] == 0
    with_return = logic.cost_of_waiting(ASSETS, DEBTS, 100, 5, 240, 60)
    assert with_return["growth"] > 0
    # Das vorhandene Geld wächst in beiden Fällen gleich, darf also keine Rolle spielen
    assert round(with_return["less"], 4) == round(logic.cost_of_waiting([], [], 100, 5, 240, 60)["less"], 4)


# --- Wünsche -----------------------------------------------------------------

WISH_GOAL = {"name": "Reise", "target": 5000.0, "monthly_rate": 100.0}


def make_wish(added, decided=None, status="open", price=100.0):
    return {"id": 1, "name": "Uhr", "price": price, "added": added, "decided": decided, "status": status}


def test_purchase_check():
    check = logic.purchase_check(200, 3700, WISH_GOAL, 5, hourly_wage=20)
    assert check["saving_days"] == 61                     # zwei Monatsraten
    assert check["delays_goal"] is True
    assert check["goal_share"] == 0.04
    assert check["work_hours"] == 10
    assert round(check["future_value"], 2) == 325.78      # 200 € · 1,05^10


def test_purchase_check_without_goal_or_wage():
    check = logic.purchase_check(200, 3700, None, 5)
    assert (check["saving_days"], check["goal_share"], check["work_hours"]) == (None, None, None)
    assert check["delays_goal"] is False


def test_purchase_does_not_delay_a_goal_that_stays_reached():
    assert logic.purchase_check(200, 5200, WISH_GOAL, 5)["delays_goal"] is False   # genau 5.000 € bleiben
    assert logic.purchase_check(201, 5200, WISH_GOAL, 5)["delays_goal"] is True


def test_purchase_can_cost_a_level():
    threshold = logic.LEVELS[2][0]
    check = logic.purchase_check(100, threshold + 50, None, 5)
    assert (check["level_before"], check["level_after"]) == (3, 2)


def test_wish_wait_counts_down():
    wish = make_wish(date(2026, 1, 1))
    assert logic.wish_wait(wish, date(2026, 1, 1)) == {"days_left": 30, "progress": 0.0}
    assert logic.wish_wait(wish, date(2026, 1, 16)) == {"days_left": 15, "progress": 0.5}
    assert logic.wish_wait(wish, date(2026, 3, 1)) == {"days_left": 0, "progress": 1.0}


def test_thoughtful_badge_rewards_waiting_not_skipping():
    def unlocked(wish):
        badges = logic.get_badges([], [], None, wishes=[wish])
        return next(b for b in badges if b["key"] == "thoughtful")["unlocked"]
    start = date(2026, 1, 1)
    assert not unlocked(make_wish(start))
    assert not unlocked(make_wish(start, date(2026, 1, 30), "skipped"))   # 29 Tage
    assert unlocked(make_wish(start, date(2026, 1, 31), "skipped"))       # 30 Tage
    assert unlocked(make_wish(start, date(2026, 1, 31), "bought"))        # auch wer kauft


def test_wishes_summary():
    start = date(2026, 1, 1)
    wishes = [make_wish(start), make_wish(start, start, "skipped", 50.0), make_wish(start, start, "bought", 20.0)]
    summary = logic.wishes_summary(wishes)
    assert (summary["open_total"], summary["skipped_total"], summary["bought_total"]) == (100, 50, 20)


def test_format_duration():
    assert logic.format_duration(1) == "1 Tag"
    assert logic.format_duration(42) == "42 Tage"
    assert logic.format_duration(90) == "rund 3 Monate"
    assert logic.format_duration(800) == "rund 2,2 Jahre"


def entry(day, amount):
    return {"day": day, "amount": amount}


def test_longest_streak_survives_a_gap():
    savings = [entry(date(2025, m, 1), 50) for m in (11, 12)] + [entry(date(2026, 1, 1), 50),
               entry(date(2026, 2, 1), -10), entry(date(2026, 3, 1), 50)]
    assert logic.longest_streak(savings) == 3                  # November bis Januar, über den Jahreswechsel
    assert logic.longest_streak([]) == 0


def test_pets_are_earned_by_saving():
    def own(months):
        savings = [entry(date(2026, m, 1), 1) for m in range(1, months + 1)]
        return [pet["key"] for pet in logic.pets(savings) if pet["unlocked"]]
    assert own(0) == []
    assert own(1) == ["hamster"]
    assert own(5) == ["hamster", "katze"]
    assert own(12) == ["hamster", "katze", "hund", "drache"]


def test_recap_year():
    savings = [entry(date(2026, 5, 1), 100)]
    assert logic.recap_year(date(2026, 12, 24), savings) == 2026
    assert logic.recap_year(date(2027, 1, 10), savings) == 2026     # im Januar das alte Jahr
    assert logic.recap_year(date(2027, 2, 1), savings) is None
    assert logic.recap_year(date(2026, 12, 24), []) is None


@pytest.mark.parametrize("nets, thoughtful, expected", [
    ([10] * 6, 0, "marathon"),
    ([10, -5, 10, 10, 10], 1, "comeback"),
    ([10, 10], 1, "adlerauge"),
    ([10, 100, 10], 0, "sprint"),
    ([10], 0, "start"),
    ([0, -20], 0, "start"),
])
def test_saver_type(nets, thoughtful, expected):
    assert logic.saver_type(nets, thoughtful) == expected


def test_year_recap():
    savings = [entry(date(2025, 12, 1), 999), entry(date(2026, 1, 5), 100), entry(date(2026, 3, 5), 300),
               entry(date(2026, 3, 9), -50)]
    start = date(2026, 1, 1)
    wishes = [make_wish(start), make_wish(start, date(2026, 2, 15), "skipped", 80.0),
              make_wish(date(2025, 1, 1), date(2025, 3, 1), "skipped", 500.0)]       # altes Jahr
    recap = logic.year_recap(2026, date(2026, 4, 2), savings, wishes)
    assert [net for _, net in recap["months"]] == [100, 0, 250, 0]
    assert (recap["saved"], recap["paid_in"], recap["months_plus"], recap["longest"]) == (350, 400, 2, 1)
    assert recap["best"] == ("2026-03", 250)
    assert (recap["thoughtful"], recap["skipped"], recap["skipped_total"]) == (1, 1, 80)
    assert len(logic.year_recap(2025, date(2026, 1, 3), savings, [])["months"]) == 12


def test_subscription_costs():
    subs = [{"amount": 10.0, "cycle": "monthly", "cancelled": None},
            {"amount": 120.0, "cycle": "yearly", "cancelled": None},
            {"amount": 5.0, "cycle": "monthly", "cancelled": date(2026, 1, 1)}]
    assert logic.subscription_totals(subs) == {"active": 20, "cancelled": 5}


def test_redirect_to_savings():
    goal = {"target": 1200, "monthly_rate": 100}
    effect = logic.redirect_to_savings(20, 0, goal, 0)
    assert effect == {"future_value": 2400, "months_sooner": 2}               # 12 statt 10 Monate
    assert logic.redirect_to_savings(20, 0, None, 5)["months_sooner"] is None
    assert logic.redirect_to_savings(20, 0, {**goal, "monthly_rate": 0}, 5)["months_sooner"] is None


RANGE_ASSETS = [{"category": "Depot", "value": 10_000}, {"category": "Bankkonto", "value": 2_000}]


def test_range_without_swings_equals_the_normal_calculation():
    """Gegenprobe: Ohne Schwankung muss in jedem Monat dasselbe herauskommen wie in der Zeitreise."""
    spread = logic.simulate_range(RANGE_ASSETS, [], 100, 5, 60, volatility=0, runs=10)
    expected = [p["total"] for p in logic.simulate_future(RANGE_ASSETS, [], 100, 5, 60)]
    for key in ("low", "middle", "high"):
        assert spread[key] == pytest.approx(expected)


def test_range_is_ordered_repeatable_and_centered():
    spread = logic.simulate_range(RANGE_ASSETS, [], 0, 5, 120)
    assert spread == logic.simulate_range(RANGE_ASSETS, [], 0, 5, 120)        # kein neuer Zufall
    assert all(a <= b <= c for a, b, c in zip(spread["low"], spread["middle"], spread["high"]))
    # Einmalanlage: Die Mitte liegt bei der angenommenen Rendite. Der 90-%-Wert folgt aus der Formel
    # der Log-Normalverteilung: exp(1,2816 × 15 % × √10).
    assert spread["middle"][120] - 2_000 == pytest.approx(10_000 * 1.05 ** 10, rel=0.04)
    assert spread["high"][120] - 2_000 == pytest.approx(10_000 * 1.05 ** 10 * math.exp(1.2816 * 0.15 * 10 ** 0.5), rel=0.05)


def test_range_without_depot_has_no_swings():
    spread = logic.simulate_range([{"category": "Bankkonto", "value": 500}], [], 10, 5, 12, into_depot=False)
    assert spread["low"][12] == spread["high"][12] == 620
