"""Zweiter Weg zu Claude: über dein eigenes Claude-Abo statt über einen API-Key.

Das offizielle Claude Agent SDK startet im Hintergrund das Programm „Claude Code“. Bist du dort
mit deinem Konto angemeldet, zählt jede Frage gegen dein Abo-Limit und kostet nichts extra.

Wichtig: Dieser Weg ist nur für dich privat auf deinem eigenen Rechner gedacht. Anthropic erlaubt
nicht, fremden Nutzern einer App den Abo-Login anzubieten. Wer die App veröffentlicht, braucht
dafür den API-Key (siehe assistant.py). Deshalb muss man das Abo in der .env bewusst einschalten,
und die App fragt nie selbst nach Zugangsdaten.

Einschalten: ASSISTENT_ZUGANG=abo in der .env, einmal anmelden (LOGIN_COMMAND), App neu starten.
"""

import asyncio
import json
import sys
import tempfile

SERVER_NAME = "rechner"
TIMEOUT_SECONDS = 120
MAX_TURNS = 6  # Sicherheitsgrenze, damit eine Frage nie endlos rechnet

# Nur die Bezeichnung für die Anleitung in der App: Der Login läuft komplett bei Anthropic.
LOGIN_COMMAND = r".venv\Lib\site-packages\claude_agent_sdk\_bundled\claude.exe auth login"


class AboError(Exception):
    """Etwas ging mit dem Abo-Zugang schief. Die Meldung ist direkt für den Nutzer gedacht."""


def is_installed():
    try:
        import claude_agent_sdk  # noqa: F401  (nur prüfen, ob es da ist)
    except ImportError:
        return False
    return True


def build_prompt(history, message):
    """Setzt den bisherigen Verlauf und die neue Frage zu einem Text zusammen.

    Claude Code könnte Gespräche selbst speichern. Dann lägen deine Finanzdaten aber zusätzlich
    in seinen Verlaufsdateien. Deshalb schicken wir den Verlauf jedes Mal mit und speichern nichts.
    """
    if not history:
        return message
    names = {"user": "Nutzer", "assistant": "Du"}
    lines = [f"{names[m['role']]}: {m['content']}" for m in history]
    return "<bisheriges_gespraech>\n" + "\n\n".join(lines) + "\n</bisheriges_gespraech>\n\n" + message


def make_tools(tool_specs, run_tool, calls):
    """Macht aus den Tool-Beschreibungen in assistant.TOOLS Tools für das Agent SDK.

    run_tool(name, eingabe) rechnet und gibt (ergebnis, ist_fehler) zurück.
    Jede Rechnung wird in `calls` notiert, damit der Chat sie anzeigen kann.
    """
    from claude_agent_sdk import tool

    def make(spec):
        @tool(spec["name"], spec["description"], spec["input_schema"])
        async def handler(tool_input):
            result, is_error = run_tool(spec["name"], tool_input)
            calls.append((spec["name"], tool_input, result))
            return {"content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False)}],
                    "is_error": is_error}
        return handler

    return [make(spec) for spec in tool_specs]


def build_options(system_prompt, tools, model, effort):
    """Claude Code kann eigentlich Dateien lesen und Befehle ausführen. Hier darf es nur rechnen."""
    from claude_agent_sdk import ClaudeAgentOptions, create_sdk_mcp_server

    return ClaudeAgentOptions(
        system_prompt=system_prompt,
        model=model,
        effort=effort,
        max_turns=MAX_TURNS,
        tools=[],                      # keine eingebauten Werkzeuge (Dateien, Befehle, Internet)
        mcp_servers={SERVER_NAME: create_sdk_mcp_server(SERVER_NAME, tools=tools)},
        allowed_tools=[f"mcp__{SERVER_NAME}__{t.name}" for t in tools],
        strict_mcp_config=True,        # keine anderen Verbindungen aus deinen Einstellungen
        setting_sources=[],            # keine persönlichen Einstellungen, Hooks oder CLAUDE.md
        cwd=tempfile.gettempdir(),     # nicht im Projektordner starten
        env={"ANTHROPIC_API_KEY": "", "ANTHROPIC_AUTH_TOKEN": ""},  # nie aus Versehen den API-Key belasten
        extra_args={"no-session-persistence": None},                # Gespräch nicht auf der Platte speichern
    )


def error_from_result(status, text):
    """Übersetzt den Fehler, mit dem Claude Code aufgehört hat."""
    lower = (text or "").lower()
    if status == 401 or "not logged in" in lower or "/login" in lower:
        return AboError("**Du bist noch nicht mit deinem Claude-Konto angemeldet.** Führe das einmal in einem "
                        "Terminal im Projektordner aus, der Login öffnet sich dann im Browser. "
                        f"Danach stell deine Frage nochmal.\n\n```powershell\n{LOGIN_COMMAND}\n```")
    if status == 429 or "limit" in lower:
        return AboError("Dein Abo-Limit ist gerade aufgebraucht. Versuch es später nochmal.")
    if "max_turns" in lower:
        return AboError("Das waren mir zu viele Rechenschritte auf einmal. Kannst du die Frage aufteilen?")
    return AboError("Claude konnte die Frage gerade nicht beantworten. Versuch es später nochmal.")


async def _run(prompt, options, query):
    from claude_agent_sdk import ResultMessage

    final = None
    # Immer bis zum Ende lesen, damit das SDK sein Programm sauber beenden kann.
    async for message in query(prompt=prompt, options=options):
        if isinstance(message, ResultMessage):
            final = message
    if final is None:
        raise error_from_result(None, "")
    if final.stop_reason == "refusal":
        return ""
    if final.is_error:
        raise error_from_result(final.api_error_status, f"{final.subtype} {final.result or ''}")
    return final.result


def ask(message, history, system_prompt, tool_specs, run_tool, model, effort, query=None):
    """Stellt eine Frage über das Abo. Gibt (antworttext, rechnungen) zurück.

    query ist nur für die Tests da: Sie setzen dort eine simulierte Funktion ein.
    """
    if not is_installed():
        raise AboError("Es fehlt ein Paket. Führe einmal aus: pip install -r requirements.txt")
    import claude_agent_sdk as sdk

    calls = []
    options = build_options(system_prompt, make_tools(tool_specs, run_tool, calls), model, effort)
    job = _run(build_prompt(history, message), options, query or sdk.query)
    # Unter Windows kann nur die Proactor-Schleife andere Programme starten; Streamlit stellt
    # manchmal eine andere ein. Deshalb legen wir hier ausdrücklich die richtige fest.
    loop_factory = asyncio.ProactorEventLoop if sys.platform == "win32" else None
    try:
        with asyncio.Runner(loop_factory=loop_factory) as runner:
            text = runner.run(asyncio.wait_for(job, TIMEOUT_SECONDS))
    except TimeoutError as error:
        raise AboError("Das hat zu lange gedauert. Versuch es nochmal.") from error
    except sdk.ResultError as error:
        raise error_from_result(error.api_error_status, f"{error.subtype} {error}") from error
    except sdk.ClaudeSDKError as error:
        raise AboError("Claude Code ließ sich nicht starten. Führe einmal aus: "
                       "pip install -r requirements.txt") from error
    return text, calls

