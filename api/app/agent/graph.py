"""LangGraph : une transition explicite par tour. Aucune boucle automatique."""
from __future__ import annotations
from datetime import datetime, timezone
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from app.schemas.agent import SessionState, Turn
from app.guardrails.protocols import Protocol, digest
from app.services.classifier import SCENARIOS, normalized, redact
import re
from app.templates.messages import MESSAGES, EMERGENCY, LABELS, QUESTIONS, OBS_LABELS, SUGGESTED, OBS_NOTICE, REPORT_PREFIX, CONFIRMATION, OBSERVATION_ALIASES, CHAT_INTRO, UNCLEAR_ANSWER, CLASSIFICATION_FALLBACK, VOICE_CONFIRM, VOICE_RETRY

def now():
    return datetime.now(timezone.utc).isoformat()

class GraphState(TypedDict, total=False):
    session: SessionState
    turn: Turn
    protocol: Protocol | None
    response: dict
    route: str
    response_prefix: str

def reset_guidance(s):
    s.protocol_id = s.protocol_version = s.protocol_digest = s.step_id = None
    s.mode = "clarify"
    s.pending_observation = None

def observation_question(s: SessionState):
    if s.mode != "blocked" or not s.scenario_confirmed:
        return None
    return next((key for key in ("victim", "consciousness", "breathing_normal")
                 if key not in s.reported_fields and getattr(s, key) == "inconnu"), None)

def observation_choices(s: SessionState, key: str):
    values = ("adulte", "enfant", "nourrisson", "inconnu") if key == "victim" else ("oui", "non", "inconnu")
    return [{"id": value, "label": OBS_LABELS[s.language][value]} for value in values]

def observation_answer(s: SessionState, key: str, text: str):
    # Réponses courtes et non ambiguës uniquement, jamais une déduction clinique.
    n = " ".join(normalized(text).split())
    for choice in observation_choices(s, key):
        value = choice["id"]
        accepted = {value, *(OBS_LABELS[lang][value] for lang in OBS_LABELS), *OBSERVATION_ALIASES.get(key, {}).get(value, ())}
        if n in {" ".join(normalized(a).split()) for a in accepted}:
            return value
    # Entités déclarées explicitement. N'infère jamais un âge, une respiration
    # normale ou une conscience à partir d'un symptôme implicite.
    if key == "victim":
        hits = []
        for value, terms in {"adulte": ("adulte", "بالغ", "كبير"), "enfant": ("enfant", "طفل", "طفلة"), "nourrisson": ("nourrisson", "bebe", "رضيع")}.items():
            if any(re.search(r"\b" + re.escape(text_key(term)) + r"\b", n) for term in terms):
                hits.append(value)
        # Une hésitation ou une négation n'est pas une déclaration de groupe.
        if len(hits) == 1 and not re.search(r"\b(peut etre|pas|ou|incertain|doute|probablement|لا|ولا)\b", n):
            return hits[0]
    return None

def text_key(text):
    return " ".join(normalized(text).split())

def explicit_confirmation(text):
    key = text_key(text)
    return next((answer for answer, phrases in CONFIRMATION.items()
                 if key in {text_key(item) for item in phrases}), None)

def public_view(s: SessionState, protocol: Protocol | None = None):
    options = [{"id": k, "label": label} for k, label in zip(SCENARIOS, LABELS[s.language])]
    message = MESSAGES[s.language].get(s.mode, MESSAGES[s.language]["blocked"])
    if s.mode == "welcome":
        message += "\n\n" + CHAT_INTRO[s.language]
    choices = []
    ref = None
    if s.mode == "guidance" and protocol is not None and s.step_id:
        step = protocol.step(s.step_id)
        message = step.text[s.language]
        choices = [{"id": c.id, "label": c.labels[s.language]} for c in step.choices]
        ref = {"fiche_id": protocol.fiche_id, "version": protocol.version,
               "step_id": step.id, "digest": digest(protocol),
               "has_audio": s.language in step.audio, "metronome_bpm": step.metronome_bpm}
    elif s.mode == "guidance":
        message = MESSAGES[s.language]["blocked"]
    question = observation_question(s)
    if question:
        if s.pending_observation and s.pending_observation.get("key") == question:
            message = VOICE_CONFIRM[s.language].format(answer=OBS_LABELS[s.language][s.pending_observation["value"]])
        else:
            message = QUESTIONS[s.language][question]
    elif s.mode == "blocked" and s.scenario_confirmed:
        # Synthèse déterministe des réponses déclarées, pas de diagnostic.
        lines = [REPORT_PREFIX[s.language]]
        for key in ("victim", "consciousness", "breathing_normal"):
            lines.append(QUESTIONS[s.language][key] + " " + OBS_LABELS[s.language][getattr(s, key)])
        message = "\n".join(lines + ["", MESSAGES[s.language]["blocked"]])
    elif s.mode == "clarify" and s.scenario and not s.scenario_confirmed:
        message = SUGGESTED[s.language].format(scenario=LABELS[s.language][SCENARIOS.index(s.scenario)])
    elif s.mode == "clarify" and s.classification in ("timeout", "busy", "unavailable"):
        message = CLASSIFICATION_FALLBACK[s.language]
    if s.mode in ("clarify", "welcome") and s.reported_fields:
        lines = [REPORT_PREFIX[s.language]] + [
            QUESTIONS[s.language][key] + " " + OBS_LABELS[s.language][getattr(s,key)]
            for key in s.reported_fields]
        message = "\n".join(lines + ["", message])
    return {"session_id": s.id, "revision": s.revision, "language": s.language,
            "mode": s.mode if s.mode != "guidance" or ref else "blocked",
            "message": message, "choices": choices, "protocol": ref,
            "observation_question": question,
            "voice_confirmation": bool(s.pending_observation),
            "observation_options": ([{"id": v, "label": OBS_LABELS[s.language][v]} for v in ("oui","non")] if s.pending_observation else observation_choices(s, question) if question else []),
            "observations": {"victim": s.victim, "consciousness": s.consciousness, "breathing_normal": s.breathing_normal, "circumstances": s.circumstances},
            "scenario": s.scenario, "scenario_confirmed": s.scenario_confirmed,
            "classification": s.classification, "scenario_options": options,
            "emergency": [{"number": item["number"], "label": item["labels"][s.language]} for item in EMERGENCY],
            "call_confirmed": s.call_confirmed, "victim": s.victim,
            "location": s.location, "notice": "prototype_non_clinique" if not ref else "approved_protocol"}

def build_graph(classifier, registry):
    def route(state):
        s = state["session"].model_copy(deep=True)
        t = state["turn"]
        if t.kind == "call_confirm":
            s.call_confirmed = True
            s.called_at = s.called_at or now()
            return {"session": s, "route": "resolve"}
        if t.kind == "text":
            # Une transcription n'est pas une observation clinique confirmée.
            if s.pending_observation:
                p = s.pending_observation
                confirmation = explicit_confirmation(t.value)
                if confirmation == "oui":
                    s.pending_observation = None
                    if observation_question(s) == p["key"]:
                        setattr(s, p["key"], p["value"])
                        if p["key"] not in s.reported_fields:
                            s.reported_fields.append(p["key"])
                    return {"session": s, "route": "report"}
                if confirmation == "non":
                    s.pending_observation = None
                    return {"session": s, "route": "report"}
                # Un nouveau message annule la proposition et est analysé normalement.
                s.pending_observation = None
            # Danger or any new observation halts guidance pending explicit confirmation.
            # "repeat" is an explicit fixed command only.
            if t.value.casefold().strip() in ("répète", "repete", "repeat", "أعد", "عاود"):
                return {"session": s, "route": "resolve"}
            # Confirmation textuelle = bilan seulement. Une fiche clinique ne démarre
            # jamais sur cette branche : resolve exige toujours kind="scenario".
            if s.mode == "clarify" and s.scenario and not s.scenario_confirmed:
                confirmation = explicit_confirmation(t.value)
                if confirmation == "oui":
                    s.scenario_confirmed = True
                    return {"session": s, "route": "resolve"}
                if confirmation == "non":
                    s.scenario = None
                    return {"session": s, "route": "report"}
            if s.mode != "guidance" and text_key(t.value) in {
                "bonjour", "salut", "salam", "سلام", "مرحبا", "bonjour medai", "merci", "شكرا", "شكرا بزاف", "qui es tu", "c est quoi medai", "comment utiliser medai", "comment ca marche", "bonjour j ai besoin d aide",
                "bilan", "resume", "donne moi le bilan", "quel est le bilan",
                "que dois je faire", "que faire", "que puis je faire", "et maintenant", "aide moi", "aidez moi", "j ai besoin d aide", "aide", "ساعدني", "شنو ندير", "ملخص الحالة",
            }:
                return {"session": s, "route": "report"}
            question = observation_question(s)
            answer = observation_answer(s, question, t.value) if question else None
            if answer is not None:
                if t.input_source == "voice":
                    s.pending_observation = {"key": question, "value": answer}
                    return {"session": s, "route": "report"}
                setattr(s, question, answer)
                if question not in s.reported_fields:
                    s.reported_fields.append(question)
                # Le bilan peut progresser, mais une fiche exige une nouvelle sélection explicite.
                return {"session": s, "route": "report"}
            if not question:
                reset_guidance(s)
                s.scenario_confirmed = False
            return {"session": s, "route": "classify"}
        if t.kind == "scenario":
            reset_guidance(s)
            s.scenario = t.value if t.value in SCENARIOS else None
            s.scenario_confirmed = s.scenario is not None
            s.classification = "button"
            return {"session": s, "route": "resolve"}
        return {"session": s, "route": "resolve"}

    def classify(state):
        s = state["session"]
        # Les doubles de test et l'ancien protocole d'évaluation restent compatibles.
        understand = getattr(classifier, "classify_interactive", classifier.classify)
        scenario, method = understand(state["turn"].value)
        # Pendant le bilan sans protocole actif, une réponse incomprise ne doit
        # pas effacer le dialogue. Un nouveau scénario reste à confirmer.
        if observation_question(s) and (scenario not in SCENARIOS or scenario == s.scenario):
            return {"session": s, "protocol": None, "response_prefix": UNCLEAR_ANSWER[s.language]}
        reset_guidance(s)
        s.scenario_confirmed = False
        s.scenario = scenario if scenario in SCENARIOS else None
        if s.scenario and not s.circumstances:
            # Description du témoin, jamais une déduction sur le mécanisme.
            s.circumstances = redact(state["turn"].value)[:250]
        s.classification = method
        s.mode = "clarify"
        return {"session": s, "protocol": None}

    def resolve(state):
        s, t = state["session"], state["turn"]
        if not s.scenario_confirmed or not s.scenario:
            return {"protocol": None}
        try:
            protocol = registry.find(s.scenario, s.victim, s.language)
        except Exception:
            protocol = None
        if protocol is None or not protocol.applicable(s):
            reset_guidance(s)
            s.mode = "blocked"
            return {"session": s, "protocol": None}
        if s.protocol_digest and (s.protocol_id != protocol.fiche_id or s.protocol_version != protocol.version or s.protocol_digest != digest(protocol)):
            reset_guidance(s)
            s.scenario_confirmed = False
            s.mode = "blocked"
            return {"session": s, "protocol": None}
        # Only an explicit scenario button can start a new protocol.
        if not s.protocol_digest:
            if t.kind != "scenario":
                s.mode = "blocked"
                return {"session": s, "protocol": None}
            s.protocol_id, s.protocol_version = protocol.fiche_id, protocol.version
            s.protocol_digest, s.step_id = digest(protocol), protocol.initial_step
            s.mode = "guidance"
        if s.mode == "guidance" and t.kind == "answer":
            step = protocol.step(s.step_id)
            choice = next((c for c in step.choices if c.id == t.value), None)
            if choice is not None and len(s.confirmed_steps) < 100:
                s.confirmed_steps.append({"fiche_id": protocol.fiche_id, "version": protocol.version, "step_id": step.id, "at": now()})
                s.step_id = choice.next_step
                s.mode = "guidance" if choice.next_step else "complete"
            elif len(s.confirmed_steps) >= 100:
                s.mode = "blocked"
        return {"session": s, "protocol": protocol}

    def render(state):
        s = state["session"]
        s.revision += 1
        view = public_view(s, state.get("protocol"))
        if state.get("response_prefix"):
            view["message"] = state["response_prefix"] + view["message"]
        return {"session": s, "response": view}

    graph = StateGraph(GraphState)
    graph.add_node("route", route)
    graph.add_node("classify", classify)
    graph.add_node("resolve", resolve)
    graph.add_node("render", render)
    graph.add_edge(START, "route")
    graph.add_conditional_edges("route", lambda state: state["route"], {"classify": "classify", "resolve": "resolve", "report": "render"})
    graph.add_edge("classify", "render")
    graph.add_edge("resolve", "render")
    graph.add_edge("render", END)
    return graph.compile()
