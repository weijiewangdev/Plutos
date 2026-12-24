"""Tests für den Zugang über das eigene Claude-Abo. Es wird nie wirklich etwas gefragt:
Eine simulierte query-Funktion spielt das Agent SDK."""

import asyncio
import json

import pytest

sdk = pytest.importorskip("claude_agent_sdk")

import abo
import assistant
from test_assistant import ASSETS, DEBTS, GOAL


def result(**changes):
    values = dict(subtype="success", duration_ms=1, duration_api_ms=1, is_error=False, num_turns=1,
                  session_id="s", result="Hallo")
    return sdk.ResultMessage(**{**values, **changes})


def fake_query(*messages, seen=None):
    async def query(prompt, options):
        if seen is not None:
            seen.append((prompt, options))
        for message in messages:
            if isinstance(message, Exception):
                raise message
            yield message
    return query


def test_abo_is_off_unless_switched_on(monkeypatch):
    monkeypatch.delenv("ASSISTENT_ZUGANG", raising=False)
    assert assistant.uses_abo() is False
    monkeypatch.setenv("ASSISTENT_ZUGANG", " Abo ")
    assert assistant.uses_abo() is True


def test_answer_and_history():
    seen, history = [], []
    answer = assistant.ask_with_abo("Wie geht's?", history, ASSETS, DEBTS, GOAL,
                                    query=fake_query(result(), seen=seen))
    assert answer.text == "Hallo"
    assert history == [{"role": "user", "content": "Wie geht's?"}, {"role": "assistant", "content": "Hallo"}]
    assert '"spargeld_eur": 4080.0' in seen[0][0]

    # Die zweite Frage bekommt den Verlauf mit, aber nur einen (den aktuellen) Datenstand
    assistant.ask_with_abo("Und jetzt?", history, ASSETS, DEBTS, GOAL, query=fake_query(result(), seen=seen))
    assert "Nutzer: Wie geht's?" in seen[1][0] and seen[1][0].count("<finanzdaten>") == 1


def test_claude_can_only_calculate():
    seen = []
    assistant.ask_with_abo("?", [], ASSETS, DEBTS, GOAL, query=fake_query(result(), seen=seen))
    options = seen[0][1]
    assert options.tools == [] and options.setting_sources == [] and options.strict_mcp_config
    assert options.allowed_tools == [f"mcp__rechner__{t['name']}" for t in assistant.TOOLS]
    assert options.env["ANTHROPIC_API_KEY"] == ""              # belastet nie den API-Key
    assert "no-session-persistence" in options.extra_args      # speichert keine Finanzdaten


def test_tools_calculate_with_python():
    calls = []
    tools = abo.make_tools(assistant.TOOLS, lambda n, i: assistant.run_tool(n, i, 4080.0), calls)
    reply = asyncio.run(tools[1].handler({"zielbetrag_eur": 5280, "monate": 12}))
    assert json.loads(reply["content"][0]["text"])["noetige_sparrate_eur"] == 100.0
    assert not reply["is_error"] and calls[0][0] == "berechne_noetige_sparrate"
    assert asyncio.run(tools[1].handler({"zielbetrag_eur": 5280, "monate": 0}))["is_error"]


@pytest.mark.parametrize("message, expected", [
    (result(is_error=True, result="Not logged in · Please run /login"), "auth login"),
    (sdk.ResultError("Not logged in", {"result": "Not logged in"}), "auth login"),
    (result(is_error=True, api_error_status=429, result="x"), "Abo-Limit"),
    (result(is_error=True, subtype="error_max_turns", result=None), "Rechenschritte"),
    (sdk.CLINotFoundError("weg"), "pip install"),
])
def test_errors_are_friendly_and_keep_history(message, expected):
    history = []
    with pytest.raises(abo.AboError) as error:
        assistant.ask_with_abo("?", history, ASSETS, DEBTS, GOAL, query=fake_query(message))
    assert expected in assistant.friendly_error(error.value)
    assert history == []


def test_refusal_gives_friendly_text():
    answer = assistant.ask_with_abo("?", [], ASSETS, DEBTS, GOAL,
                                    query=fake_query(result(is_error=True, stop_reason="refusal", result=None)))
    assert "leider" in answer.text
