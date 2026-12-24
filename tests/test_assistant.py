"""Tests für den KI-Assistenten. Es wird kein echter API-Aufruf gemacht:
ein simulierter Client spielt Claude und gibt vorbereitete Antworten zurück."""

import json
from datetime import date
from types import SimpleNamespace as NS

import anthropic
import pytest

import assistant
import logic

ASSETS = [
    {"id": 1, "name": "ETF-Sparplan", "category": "Depot", "value": 3200.0},
    {"id": 2, "name": "Girokonto", "category": "Bankkonto", "value": 1500.0},
    {"id": 3, "name": "Jordan 1", "category": "Sneaker", "value": 420.0},
]
DEBTS = [{"id": 1, "name": "Handy", "category": "Ratenkauf", "amount": 620.0}]
GOAL = {"name": "Auto", "target": 12000.0, "monthly_rate": 250.0}
TODAY = date(2026, 11, 4)


def test_uses_current_sonnet_model():
    assert assistant.MODEL == "claude-sonnet-5-5"


def test_context_contains_debts_and_net_worth():
    ctx = assistant.build_context(ASSETS, DEBTS, GOAL, today=TODAY)
    assert ctx["vermoegen_eur"] == 5120.0
    assert ctx["schulden_eur"] == 620.0
    assert ctx["nettovermoegen_eur"] == 4500.0
    assert ctx["schulden"] == [{"name": "Handy", "art": "Ratenkauf", "betrag_eur": 620.0}]
    # Sparziel rechnet mit dem Spargeld (ohne Sneaker): 7920 / 250 = 31,68, also 32 Monate
    assert ctx["spargeld_eur"] == 4080.0
    assert ctx["sparziel"]["fehlender_betrag_eur"] == 7920.0
    assert ctx["sparziel"]["monate_bis_ziel"] == 32
    assert ctx["sparziel"]["voraussichtlich_erreicht_im"] == "Juli 2029"


def test_category_shares_add_up_to_100_percent_despite_debts():
    ctx = assistant.build_context(ASSETS, DEBTS, GOAL, today=TODAY)
    shares = [c["anteil_am_vermoegen_prozent"] for c in ctx["kategorien"]]
    assert shares == [62.5, 29.3, 8.2]
    assert abs(sum(shares) - 100) < 0.5


def test_context_without_data():
    ctx = assistant.build_context([], [], None, today=TODAY)
    assert ctx["nettovermoegen_eur"] == 0 and ctx["kategorien"] == [] and ctx["sparziel"] is None


def test_tool_months_until_amount():
    result, is_error = assistant.run_tool(
        "berechne_monate_bis_betrag", {"zielbetrag_eur": 50000, "monatliche_sparrate_eur": 250}, 4500.0, TODAY)
    assert not is_error
    assert result["monate"] == 182  # 45500 / 250 = 182
    assert result["entspricht"] == "15 Jahre und 2 Monate"
    assert result["voraussichtlich_erreicht_im"] == "Januar 2042"


def test_tool_required_rate():
    result, is_error = assistant.run_tool("berechne_noetige_sparrate", {"zielbetrag_eur": 12000, "monate": 12}, 4500.0)
    assert not is_error and result["noetige_sparrate_eur"] == 625.0


@pytest.mark.parametrize("name, tool_input", [
    ("berechne_monate_bis_betrag", {"zielbetrag_eur": 0, "monatliche_sparrate_eur": 100}),
    ("berechne_monate_bis_betrag", {"zielbetrag_eur": 1000, "monatliche_sparrate_eur": -5}),
    ("berechne_noetige_sparrate", {"zielbetrag_eur": 1000, "monate": 0}),
    ("gibt_es_nicht", {"zielbetrag_eur": 1000}),
])
def test_tool_rejects_invalid_input(name, tool_input):
    result, is_error = assistant.run_tool(name, tool_input, 0.0)
    assert is_error and "fehler" in result


def test_unknown_tool_lists_valid_names():
    result, _ = assistant.run_tool("Berechne_Monate", {"zielbetrag_eur": 1000}, 0.0)
    assert "berechne_monate_bis_betrag" in result["fehler"]


def test_missing_api_key(monkeypatch):
    monkeypatch.delenv("ASSISTENT_ZUGANG", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    with pytest.raises(assistant.MissingApiKeyError) as error:
        assistant.ask("Hallo", [], ASSETS, DEBTS, GOAL)
    assert "API-Key" in assistant.friendly_error(error.value)


class FakeClaude:
    """Simuliert die API: erst ein Tool-Aufruf, dann eine Textantwort."""

    def __init__(self):
        self.requests = []
        self.beta = NS(messages=self)

    def create(self, **kwargs):
        self.requests.append(kwargs)
        if len(self.requests) == 1:
            return NS(stop_reason="tool_use", content=[
                NS(type="thinking", thinking=""),
                NS(type="tool_use", id="tu_1", name="berechne_monate_bis_betrag",
                   input={"zielbetrag_eur": 50000, "monatliche_sparrate_eur": 250}),
            ])
        return NS(stop_reason="end_turn", content=[NS(type="text", text="182 Monate. 🚀")])


def test_tool_loop_sends_python_result_back_to_claude():
    fake = FakeClaude()
    history = []
    answer = assistant.ask("Wie lange bis 50.000 €?", history, ASSETS, DEBTS, GOAL, client=fake)

    assert answer.text == "182 Monate. 🚀"
    assert [call[0] for call in answer.tool_calls] == ["berechne_monate_bis_betrag"]
    assert [m["role"] for m in history] == ["user", "assistant", "user", "assistant"]

    first, second = fake.requests
    assert first["model"] == "claude-sonnet-5-5"
    assert first["output_config"] == {"effort": "medium"}
    assert '"nettovermoegen_eur": 4500.0' in first["messages"][0]["content"]
    tool_result = second["messages"][2]["content"][0]
    assert tool_result["tool_use_id"] == "tu_1"
    assert json.loads(tool_result["content"])["monate"] == 184  # 45.920 / 250, mit Schulden und ohne Sneaker


def test_history_unchanged_after_error():
    class Broken:
        beta = NS(messages=NS(create=lambda **kw: (_ for _ in ()).throw(anthropic.APIConnectionError(request=None))))

    history = [{"role": "user", "content": "alt"}, {"role": "assistant", "content": "alt"}]
    before = list(history)
    with pytest.raises(anthropic.APIConnectionError) as error:
        assistant.ask("Neu", history, ASSETS, DEBTS, GOAL, client=Broken())
    assert history == before
    assert "Verbindung" in assistant.friendly_error(error.value)


def test_refusal_gives_friendly_text():
    client = NS(beta=NS(messages=NS(create=lambda **kw: NS(stop_reason="refusal", content=[]))))
    answer = assistant.ask("…", [], ASSETS, DEBTS, GOAL, client=client)
    assert "leider" in answer.text


def test_context_contains_deadline_plan():
    # 7.920 € fehlen, bis 1. Mai 2027 sind es 6 Monate: 1.320 € pro Monat nötig
    goal = {**GOAL, "deadline": date(2027, 5, 1)}
    deadline = assistant.build_context(ASSETS, DEBTS, goal, today=TODAY)["sparziel"]["zieldatum"]
    assert deadline["datum"] == "2027-05-01"
    assert deadline["monate_bis_datum"] == 6
    assert deadline["noetige_sparrate_eur"] == 1320.0
    assert deadline["im_plan"] is False
    assert assistant.build_context(ASSETS, DEBTS, GOAL, today=TODAY)["sparziel"]["zieldatum"] is None


def test_tool_future_matches_logic():
    result, is_error = assistant.run_tool(
        "berechne_zukunft",
        {"jahre": 10, "monatliche_sparrate_eur": 100, "rendite_prozent": 5, "inflation_prozent": 2},
        0, today=date(2026, 1, 1), assets=ASSETS, debts=DEBTS)
    end = logic.simulate_future(ASSETS, DEBTS, 100, 5, 120)[-1]
    assert not is_error
    assert result["spargeld_dann_eur"] == round(end["total"], 2)
    assert result["davon_rendite_eur"] == round(end["gains"], 2)
    assert result["entspricht_heutiger_kaufkraft_eur"] < result["spargeld_dann_eur"]
    assert "keine Prognose" in result["hinweis"]


def test_tool_purchase_check():
    result, is_error = assistant.run_tool("pruefe_kauf", {"preis_eur": 300}, 1000, goal=GOAL)
    assert not is_error
    assert result["spargeld_nachher_eur"] == 700
    assert result["sparziel_verschiebt_sich_um_diese_tage"] == result["so_viele_tage_sparst_du_dafuer"]


@pytest.mark.parametrize("name, tool_input", [
    ("berechne_zukunft", {}),
    ("berechne_zukunft", {"jahre": 41, "monatliche_sparrate_eur": 1, "rendite_prozent": 5, "inflation_prozent": 2}),
    ("berechne_zukunft", {"jahre": 5, "monatliche_sparrate_eur": 1, "rendite_prozent": 50, "inflation_prozent": 2}),
    ("pruefe_kauf", {"preis_eur": 0}),
    ("pruefe_kauf", {"preis_eur": True}),
])
def test_new_tools_reject_invalid_input(name, tool_input):
    result, is_error = assistant.run_tool(name, tool_input, 1000)
    assert is_error and "fehler" in result


def test_context_contains_only_open_wishes():
    wishes = [
        {"name": "Uhr", "price": 99.0, "added": date(2026, 1, 1), "status": "open", "decided": None},
        {"name": "Alt", "price": 10.0, "added": date(2026, 1, 1), "status": "bought", "decided": date(2026, 1, 2)},
    ]
    context = assistant.build_context(ASSETS, DEBTS, GOAL, date(2026, 1, 11), wishes)
    assert context["wuensche"] == [{"name": "Uhr", "preis_eur": 99.0, "bedenkzeit_noch_tage": 20}]
    assert context["annahmen"]["rendite_depot_prozent"] == logic.DEFAULT_ASSUMPTIONS["annual_return"]
