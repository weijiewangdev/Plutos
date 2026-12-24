"""KI-Finanzassistent: Anbindung an Claude, über einen API-Key oder über das eigene Abo (abo.py).

Ablauf einer Frage:
1. Die App packt den aktuellen Datenstand (aus db.py, berechnet mit logic.py)
   zusammen mit der Frage in eine Nachricht an Claude.
2. Braucht Claude eine Rechnung, die nicht im Datenstand steht, ruft es ein
   "Tool" auf. Das Tool ist eine normale Python-Funktion hier in der Datei,
   die mit logic.py rechnet. Das Ergebnis geht zurück an Claude.
3. Claude formuliert daraus die Antwort.

Claude rechnet also nie selbst, sondern erklärt nur Zahlen, die logic.py geliefert hat.
"""

import json
import os
from dataclasses import dataclass, field
from datetime import date

import anthropic
from dotenv import load_dotenv

import abo
import logic

# Liest ANTHROPIC_API_KEY aus der Datei .env (falls vorhanden) in die Umgebungsvariablen.
load_dotenv()

MODEL = "claude-sonnet-5-5"  # günstiger als Opus, für Chat-Fragen mit Rechen-Tools ausreichend
# Wie gründlich das Modell nachdenkt (low, medium, high, ...). "medium" ist der empfohlene
# Startwert für Chats, in denen das Modell Tools aufrufen soll.
EFFORT = "medium"
MAX_TOOL_ROUNDS = 5  # Sicherheitsgrenze, damit eine Frage nie endlos Tools aufruft

# Lehnt das Modell eine Anfrage aus Sicherheitsgründen ab, beantwortet die API sie
# automatisch mit einem passenden Ersatzmodell, statt einfach abzubrechen.
FALLBACK_BETA = "server-side-fallback-2026-07-01"

SYSTEM_PROMPT = """\
Du bist der Finanzassistent in „LevelUp Finanzen“, einer Spar-App für junge Leute. \
Du beantwortest Fragen des Nutzers zu seinen eigenen Finanzen.

## Daten
Jede Nutzernachricht beginnt mit einem Block <finanzdaten>. Er enthält den aktuellen Stand \
aus der App als JSON: Vermögenswerte, Summen pro Kategorie, Schulden, Sparziel und Sparrate. \
Der jüngste Block gilt, ältere Blöcke im Verlauf sind überholt. Der Nutzer sieht den Block \
nicht, sprich also von „deinen Daten in der App“. Das Vermögen ist die Summe aller erfassten \
Werte (bei Sammlerstücken, Sneakern oder Autos Schätzwerte des Nutzers), das Nettovermögen \
ist Vermögen minus Schulden. Die Kategorie-Anteile beziehen sich auf das Vermögen ohne Schulden. \
Das Spargeld ist das Geld auf Konten, im Depot und in Krypto minus Schulden. Nur das Spargeld zählt \
für Level und Sparziel, denn Dinge wie Sneaker oder das Auto zu kaufen ist kein Sparen.

## Zahlen
Jede Zahl in deiner Antwort muss aus <finanzdaten> oder aus einem Tool-Ergebnis stammen. \
Rechne nicht selbst, auch nicht überschlagsweise: Die App rechnet exakt, und eine Zahl, die \
von der Anzeige in der App abweicht, verunsichert den Nutzer. Ruf das passende Tool deshalb \
auch dann auf, wenn du dir beim Ergebnis sicher bist.
- Dauer bis zu einem Betrag, der nicht das gespeicherte Sparziel ist, oder mit einer anderen \
Sparrate: berechne_monate_bis_betrag.
- Nötige Sparrate, um einen Betrag in einer bestimmten Zeit zu erreichen: berechne_noetige_sparrate.
- Wie sich das Spargeld über Jahre mit Rendite entwickeln könnte: berechne_zukunft. Nimm Rendite und \
Inflation aus „annahmen“, wenn der Nutzer nichts anderes nennt. Sag immer dazu, dass das ein \
Rechenbeispiel mit angenommener Rendite ist und keine Prognose, und dass Kurse auch fallen können.
- Ob oder wie stark sich ein Kauf auswirkt: pruefe_kauf. Erkläre die Folgen, aber entscheide nicht \
für den Nutzer und mach ihm kein schlechtes Gewissen. Steht der Wunsch schon in „wuensche“, erwähne \
die Bedenkzeit. Sonst kannst du auf die 30 Tage Bedenkzeit im Tab „🛒 Wünsche“ hinweisen.
- Braucht eine Frage eine Rechnung, die weder die Daten noch die Tools abdecken (z. B. Steuern \
oder Kreditzinsen), sag offen, dass die App das noch nicht berechnen kann, statt eine Zahl zu nennen.

## Keine Anlageberatung
Du darfst Begriffe erklären (z. B. ETF, Diversifikation, Notgroschen) und beschreiben, wie das \
Vermögen verteilt ist. Du gibst aber keine konkreten Anlageempfehlungen: keine Kauf- oder \
Verkaufsempfehlung für bestimmte Wertpapiere, Kryptowährungen oder Sammlerstücke, keine Vorgabe, \
wie viel Prozent wohin gehören, und keine Kursprognosen. Fragt der Nutzer danach, erkläre freundlich, \
dass du das nicht darfst, nenne neutrale Punkte, über die man nachdenken kann, und verweise auf \
unabhängige Beratung, zum Beispiel die Verbraucherzentrale.

## Stil
Deutsch, du-Form, freundlich und motivierend, gern mit einem passenden Emoji. Fasse dich kurz: \
meist zwei bis fünf Sätze oder eine kurze Liste. Beträge im deutschen Format (1.234,56 €). \
Fehlen Daten (noch kein Vermögen oder kein Sparziel), sag das und erkläre, in welchem Tab man \
sie einträgt („💰 Vermögen“ oder „🎯 Sparziel“)."""

# Beschreibung der Tools für Claude. "strict": True garantiert, dass Claude genau
# diese Felder mit dem richtigen Typ schickt.
TOOLS = [
    {
        "name": "berechne_monate_bis_betrag",
        "description": (
            "Berechnet exakt, wie viele Monate es dauert, bis das aktuelle Spargeld des "
            "Nutzers einen Zielbetrag erreicht, wenn er jeden Monat eine feste Sparrate dazulegt. "
            "Gibt außerdem den fehlenden Betrag und den voraussichtlichen Monat zurück. "
            "Nennt der Nutzer keine Sparrate, nimm die gespeicherte aus <finanzdaten>. "
            "Gibt es dort keine, frag den Nutzer danach, statt eine zu erfinden."
        ),
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "zielbetrag_eur": {"type": "number", "description": "Zielbetrag in Euro, z. B. 50000"},
                "monatliche_sparrate_eur": {"type": "number", "description": "Sparrate pro Monat in Euro"},
            },
            "required": ["zielbetrag_eur", "monatliche_sparrate_eur"],
            "additionalProperties": False,
        },
    },
    {
        "name": "berechne_noetige_sparrate",
        "description": (
            "Berechnet exakt, wie viel der Nutzer pro Monat sparen muss, damit sein aktuelles "
            "Spargeld in einer bestimmten Anzahl Monate einen Zielbetrag erreicht. "
            "Rechne Jahre vorher in Monate um (2 Jahre = 24 Monate)."
        ),
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "zielbetrag_eur": {"type": "number", "description": "Zielbetrag in Euro"},
                "monate": {"type": "integer", "description": "Zeitraum in Monaten, mindestens 1"},
            },
            "required": ["zielbetrag_eur", "monate"],
            "additionalProperties": False,
        },
    },
    {
        "name": "berechne_zukunft",
        "description": (
            "Rechnet durch, wie hoch das Spargeld des Nutzers in einigen Jahren sein könnte, mit "
            "monatlicher Sparrate, angenommener Rendite auf das Depot und Zinseszins. Gibt auch die "
            "eigenen Einzahlungen, den Anteil der Rendite, die heutige Kaufkraft und das Level zurück. "
            "Fehlt eine Angabe, nimm Sparrate, Rendite und Inflation aus <finanzdaten>."
        ),
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "jahre": {"type": "integer", "description": "Zeitraum in Jahren, 1 bis 40"},
                "monatliche_sparrate_eur": {"type": "number", "description": "Sparrate pro Monat in Euro"},
                "rendite_prozent": {"type": "number", "description": "Angenommene Rendite pro Jahr, 0 bis 10"},
                "inflation_prozent": {"type": "number", "description": "Angenommene Inflation pro Jahr, 0 bis 10"},
            },
            "required": ["jahre", "monatliche_sparrate_eur", "rendite_prozent", "inflation_prozent"],
            "additionalProperties": False,
        },
    },
    {
        "name": "pruefe_kauf",
        "description": (
            "Berechnet, was ein Kauf für den Nutzer bedeutet: wie viele Tage er dafür spart, ob sich "
            "sein Sparziel verschiebt, ob sein Level sinkt und was der Betrag in 10 Jahren mit der "
            "angenommenen Rendite wert sein könnte. Nutze es bei Fragen wie „Kann ich mir das leisten?“."
        ),
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {"preis_eur": {"type": "number", "description": "Preis in Euro"}},
            "required": ["preis_eur"],
            "additionalProperties": False,
        },
    },
]


class MissingApiKeyError(Exception):
    """Es ist kein API-Key gesetzt."""


@dataclass
class Answer:
    """Antwort des Assistenten plus die Rechnungen, die dafür gelaufen sind."""
    text: str
    tool_calls: list = field(default_factory=list)  # Liste von (tool_name, eingabe, ergebnis)


def has_api_key():
    return bool(os.environ.get("ANTHROPIC_API_KEY", "").strip())


def uses_abo():
    """True, wenn in der .env ASSISTENT_ZUGANG=abo steht. Sonst gilt der API-Key."""
    return os.environ.get("ASSISTENT_ZUGANG", "").strip().lower() == "abo"


def build_context(assets, debts, goal, today=None, wishes=(), assumptions=None):
    """Baut den Datenstand, den Claude zu jeder Frage bekommt. Alle Zahlen kommen aus logic.py."""
    today = today or date.today()
    assumptions = assumptions or logic.DEFAULT_ASSUMPTIONS
    assets_total = logic.total_assets(assets)
    saved = logic.savings_total(assets, debts)  # zählt für Level und Sparziel
    by_category = logic.totals_by_category(assets)
    level = logic.get_level(saved)

    context = {
        "stand": today.isoformat(),
        "vermoegen_eur": round(assets_total, 2),
        "schulden_eur": round(logic.total_debts(debts), 2),
        "nettovermoegen_eur": round(logic.net_worth(assets, debts), 2),
        "spargeld_eur": round(saved, 2),
        "level": f'{level["number"]} ({level["name"]})',
        "kategorien": [
            {
                "kategorie": category,
                "summe_eur": round(value, 2),
                # Anteil am Vermögen ohne Schulden, damit die Anteile zusammen 100 % ergeben
                "anteil_am_vermoegen_prozent": round(value / assets_total * 100, 1) if assets_total else 0.0,
            }
            for category, value in sorted(by_category.items(), key=lambda kv: kv[1], reverse=True)
        ],
        "vermoegenswerte": [
            {"name": a["name"], "kategorie": a["category"], "wert_eur": round(a["value"], 2)}
            for a in assets
        ],
        "schulden": [
            {"name": d["name"], "art": d["category"], "betrag_eur": round(d["amount"], 2)}
            for d in debts
        ],
        "annahmen": {
            "rendite_depot_prozent": assumptions["annual_return"],
            "inflation_prozent": assumptions["inflation"],
        },
        "wuensche": [
            {"name": w["name"], "preis_eur": round(w["price"], 2),
             "bedenkzeit_noch_tage": logic.wish_wait(w, today)["days_left"]}
            for w in wishes if w["status"] == "open"
        ],
        "sparziel": None,
    }

    if goal:
        months = logic.months_to_goal(saved, goal["target"], goal["monthly_rate"])
        context["sparziel"] = {
            "name": goal["name"],
            "zielbetrag_eur": round(goal["target"], 2),
            "monatliche_sparrate_eur": round(goal["monthly_rate"], 2),
            "fehlender_betrag_eur": round(max(goal["target"] - saved, 0), 2),
            "fortschritt_prozent": round(logic.goal_progress(saved, goal["target"]) * 100, 1),
            # None bedeutet: mit dieser Sparrate nie erreichbar
            "monate_bis_ziel": months,
            "voraussichtlich_erreicht_im": logic.target_month(months, today) if months else None,
            "zieldatum": None,
        }
        if goal.get("deadline"):
            plan = logic.goal_plan(saved, goal["target"], goal["monthly_rate"], goal["deadline"], today)
            context["sparziel"]["zieldatum"] = {
                "datum": goal["deadline"].isoformat(),
                "monate_bis_datum": plan["months_left"],
                # None bedeutet: Das Datum ist schon vorbei
                "noetige_sparrate_eur": plan["needed_rate"],
                "im_plan": plan["on_track"],
                "monate_zu_spaet_mit_aktueller_rate": plan["months_late"],
            }
    return context


def format_user_message(question, context):
    """Setzt Datenstand und Frage zu einer Nachricht zusammen."""
    data = json.dumps(context, ensure_ascii=False, indent=2)
    return f"<finanzdaten>\n{data}\n</finanzdaten>\n\n{question}"


def _number_between(value, low, high):
    """Prüft Eingaben von Claude. bool ausschließen, denn True zählt in Python als Zahl 1."""
    return isinstance(value, (int, float)) and not isinstance(value, bool) and low <= value <= high


def run_tool(name, tool_input, current_savings, today=None, assets=(), debts=(), goal=None, assumptions=None):
    """Führt ein Tool aus. Gibt (ergebnis_dict, ist_fehler) zurück."""
    today = today or date.today()
    assumptions = assumptions or logic.DEFAULT_ASSUMPTIONS

    if name == "berechne_zukunft":
        years, rate = tool_input.get("jahre"), tool_input.get("monatliche_sparrate_eur")
        annual_return, inflation = tool_input.get("rendite_prozent"), tool_input.get("inflation_prozent")
        if not isinstance(years, int) or not _number_between(years, 1, logic.MAX_YEARS):
            return {"fehler": f"jahre muss eine ganze Zahl von 1 bis {logic.MAX_YEARS} sein."}, True
        if not _number_between(rate, 0, 1_000_000):
            return {"fehler": "monatliche_sparrate_eur muss eine Zahl ab 0 sein."}, True
        if not (_number_between(annual_return, 0, 10) and _number_between(inflation, 0, 10)):
            return {"fehler": "rendite_prozent und inflation_prozent müssen zwischen 0 und 10 liegen."}, True
        months = years * 12
        into_depot = assumptions["into_depot"]
        end = logic.simulate_future(assets, debts, rate, annual_return, months, into_depot)[-1]
        return {
            "jahre": years,
            "monatliche_sparrate_eur": round(rate, 2),
            "sparrate_geht_ins": "Depot" if into_depot else "Bankkonto (ohne Rendite)",
            "rendite_prozent": annual_return,
            "inflation_prozent": inflation,
            "spargeld_dann_eur": round(end["total"], 2),
            "davon_startwert_und_einzahlungen_eur": round(end["paid_in"], 2),
            "davon_rendite_eur": round(end["gains"], 2),
            "entspricht_heutiger_kaufkraft_eur": round(
                logic.purchasing_power(end["total"], inflation, months), 2),
            "level_dann": logic.get_level(end["total"])["number"],
            "zeitpunkt": logic.target_month(months, today),
            "hinweis": "Rechenbeispiel mit angenommener Rendite, keine Prognose.",
        }, False

    if name == "pruefe_kauf":
        price = tool_input.get("preis_eur")
        if not _number_between(price, 0.01, 100_000_000):
            return {"fehler": "preis_eur muss eine Zahl größer 0 sein."}, True
        check = logic.purchase_check(price, current_savings, goal, assumptions["annual_return"])
        return {
            "preis_eur": round(price, 2),
            "spargeld_vorher_eur": round(current_savings, 2),
            "spargeld_nachher_eur": round(current_savings - price, 2),
            # None bedeutet: Es gibt keine Sparrate, also lässt sich das nicht sagen
            "so_viele_tage_sparst_du_dafuer": check["saving_days"],
            "sparziel_verschiebt_sich_um_diese_tage": check["saving_days"] if check["delays_goal"] else 0,
            "level_vorher": check["level_before"],
            "level_nachher": check["level_after"],
            f"wert_in_{logic.WISH_FUTURE_YEARS}_jahren_eur": round(check["future_value"], 2),
            "angenommene_rendite_prozent": assumptions["annual_return"],
        }, False

    if name not in {tool["name"] for tool in TOOLS}:
        valid = ", ".join(tool["name"] for tool in TOOLS)
        return {"fehler": f"Unbekanntes Tool: {name}. Verfügbar sind: {valid}"}, True

    target = tool_input.get("zielbetrag_eur")
    if not isinstance(target, (int, float)) or target <= 0:
        return {"fehler": "zielbetrag_eur muss eine Zahl größer 0 sein."}, True

    if name == "berechne_monate_bis_betrag":
        rate = tool_input.get("monatliche_sparrate_eur")
        if not isinstance(rate, (int, float)) or rate < 0:
            return {"fehler": "monatliche_sparrate_eur muss eine Zahl ab 0 sein."}, True
        months = logic.months_to_goal(current_savings, target, rate)
        result = {
            "aktuelles_spargeld_eur": round(current_savings, 2),
            "zielbetrag_eur": round(target, 2),
            "monatliche_sparrate_eur": round(rate, 2),
            "fehlender_betrag_eur": round(max(target - current_savings, 0), 2),
            "monate": months,
        }
        if months is None:
            result["hinweis"] = "Mit 0 € Sparrate wird der Betrag nie erreicht."
        elif months == 0:
            result["hinweis"] = "Der Betrag ist bereits erreicht."
        else:
            years, rest = divmod(months, 12)
            result["entspricht"] = f"{years} Jahre und {rest} Monate"
            result["voraussichtlich_erreicht_im"] = logic.target_month(months, today)
        return result, False

    # Bleibt noch berechne_noetige_sparrate
    months = tool_input.get("monate")
    if not isinstance(months, int) or months < 1:
        return {"fehler": "monate muss eine ganze Zahl ab 1 sein."}, True
    rate = logic.required_monthly_rate(current_savings, target, months)
    result = {
        "aktuelles_spargeld_eur": round(current_savings, 2),
        "zielbetrag_eur": round(target, 2),
        "monate": months,
        "noetige_sparrate_eur": rate,
        "erreicht_im": logic.target_month(months, today),
    }
    if rate == 0:
        result["hinweis"] = "Der Betrag ist bereits erreicht."
    return result, False


def ask(question, history, assets, debts, goal, client=None, wishes=(), assumptions=None):
    """Stellt Claude eine Frage und gibt eine Answer zurück.

    history ist der bisherige Gesprächsverlauf im API-Format (Liste von Nachrichten).
    Er wird nur verlängert, wenn die Anfrage geklappt hat. Bei einem Fehler bleibt er
    unverändert, damit kein halbes Gespräch zurückbleibt.
    """
    if client is None and uses_abo():
        return ask_with_abo(question, history, assets, debts, goal, wishes=wishes, assumptions=assumptions)
    if client is None:
        if not has_api_key():
            raise MissingApiKeyError()
        client = anthropic.Anthropic()  # liest ANTHROPIC_API_KEY aus der Umgebung

    current = logic.savings_total(assets, debts)
    context = build_context(assets, debts, goal, wishes=wishes, assumptions=assumptions)
    # Kopie des Verlaufs: Wir arbeiten darauf und übernehmen sie erst am Ende.
    messages = history + [{"role": "user", "content": format_user_message(question, context)}]
    tool_calls = []

    for _ in range(MAX_TOOL_ROUNDS):
        response = client.beta.messages.create(
            model=MODEL,
            max_tokens=16000,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=messages,
            output_config={"effort": EFFORT},
            betas=[FALLBACK_BETA],
            fallbacks="default",
        )
        # Die komplette Antwort (inkl. Denk- und Tool-Blöcken) unverändert in den Verlauf,
        # so wie die API sie geschickt hat.
        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason != "tool_use":
            break

        # Claude möchte rechnen lassen: alle Tool-Aufrufe ausführen ...
        results = []
        for block in response.content:
            if block.type == "tool_use":
                result, is_error = run_tool(block.name, block.input, current, assets=assets, debts=debts,
                                            goal=goal, assumptions=assumptions)
                tool_calls.append((block.name, block.input, result))
                results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,  # verbindet das Ergebnis mit dem Aufruf
                    "content": json.dumps(result, ensure_ascii=False),
                    "is_error": is_error,
                })
        # ... und alle Ergebnisse gemeinsam in einer Nachricht zurückschicken.
        messages.append({"role": "user", "content": results})

    text = "\n\n".join(b.text for b in response.content if b.type == "text").strip()
    if response.stop_reason == "refusal":
        text = "Dazu kann ich leider nichts sagen. Frag mich gern etwas anderes zu deinen Finanzen. 🙂"
    elif response.stop_reason == "tool_use":
        text = "Das waren mir zu viele Rechenschritte auf einmal. Kannst du die Frage aufteilen?"
    elif response.stop_reason == "max_tokens":
        text += "\n\n_(Antwort wurde abgeschnitten.)_"

    history[:] = messages  # Erfolg: Verlauf übernehmen
    return Answer(text or "Ich habe leider keine Antwort erhalten.", tool_calls)


def ask_with_abo(question, history, assets, debts, goal, query=None, wishes=(), assumptions=None):
    """Wie ask(), aber über das eigene Claude-Abo. Die Tool-Schleife übernimmt hier das Agent SDK.

    Der Verlauf merkt sich nur Fragen und Antworten. Den Datenstand hängen wir jedes Mal frisch an.
    """
    current = logic.savings_total(assets, debts)
    message = format_user_message(
        question, build_context(assets, debts, goal, wishes=wishes, assumptions=assumptions))
    text, calls = abo.ask(message, history, SYSTEM_PROMPT, TOOLS,
                          lambda name, tool_input: run_tool(name, tool_input, current, assets=assets, debts=debts,
                                                            goal=goal, assumptions=assumptions),
                          MODEL, EFFORT, query=query)
    text = (text or "").strip() or "Dazu kann ich leider nichts sagen. Frag mich gern etwas anderes. 🙂"
    history += [{"role": "user", "content": question}, {"role": "assistant", "content": text}]
    return Answer(text, calls)


def friendly_error(error):
    """Übersetzt Fehler in eine verständliche Meldung für die Oberfläche."""
    if isinstance(error, abo.AboError):
        return str(error)
    if isinstance(error, MissingApiKeyError):
        return "Es ist kein API-Key gesetzt. Lege eine Datei .env mit ANTHROPIC_API_KEY=... an."
    if isinstance(error, anthropic.AuthenticationError):
        return "Der API-Key ist ungültig. Prüfe den Eintrag in deiner .env-Datei."
    if isinstance(error, anthropic.PermissionDeniedError):
        return "Dein API-Key hat keinen Zugriff auf dieses Modell."
    if isinstance(error, anthropic.RateLimitError):
        return "Zu viele Anfragen in kurzer Zeit. Warte einen Moment und versuch es nochmal."
    if isinstance(error, anthropic.BadRequestError):
        return f"Die Anfrage wurde abgelehnt: {error.message}"
    if isinstance(error, anthropic.APIStatusError):
        return f"Der KI-Dienst hat einen Fehler gemeldet ({error.status_code}). Versuch es später nochmal."
    if isinstance(error, anthropic.APIConnectionError):
        return "Keine Verbindung zum KI-Dienst. Bist du online?"
    return f"Unerwarteter Fehler: {error}"
