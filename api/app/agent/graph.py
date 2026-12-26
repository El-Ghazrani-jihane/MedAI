"""LangGraph : une transition explicite par tour. Aucune boucle automatique."""
from __future__ import annotations
from datetime import datetime, timezone
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from app.schemas.agent import SessionState, Turn
from app.guardrails.protocols import Protocol, digest
from app.services.classifier import SCENARIOS, normalized
from app.templates.messages import MESSAGES, EMERGENCY, LABELS, QUESTIONS, OBS_LABELS, SUGGESTED, OBS_NOTICE, REPORT_PREFIX

def now():
    return datetime.now(timezone.utc).isoformat()

class GraphState(TypedDict, total=False):
    session: SessionState
    turn: Turn
    protocol: Protocol | None
    response: dict
    route: str

def reset_guidance(s):
    s.protocol_id = s.protocol_version = s.protocol_digest = s.step_id = None
    s.mode = "clarify"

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
        accepted = {value, *(OBS_LABELS[lang][value] for lang in OBS_LABELS)}
        if n in {" ".join(normalized(a).split()) for a in accepted}:
            return value
    return None

def public_view(s: SessionState, protocol: Protocol | None = None):
    options = [{"id": k, "label": label} for k, label in zip(SCENARIOS, LABELS[s.language])]
    message = MESSAGES[s.language].get(s.mode, MESSAGES[s.language]["blocked"])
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
        message = OBS_NOTICE[s.language] + QUESTIONS[s.language][question]
    elif s.mode == "blocked" and s.scenario_confirmed:
        # Synthèse déterministe des réponses déclarées, pas de diagnostic.
        lines = [REPORT_PREFIX[s.language]]
        for key in ("victim", "consciousness", "breathing_normal"):
            lines.append(QUESTIONS[s.language][key] + " " + OBS_LABELS[s.language][getattr(s, key)])
        message = "\n".join(lines + ["", MESSAGES[s.language]["blocked"]])
    elif s.mode == "clarify" and s.scenario and not s.scenario_confirmed:
        message = SUGGESTED[s.language].format(scenario=LABELS[s.language][SCENARIOS.index(s.scenario)])
    return {"session_id": s.id, "revision": s.revision, "language": s.language,
            "mode": s.mode if s.mode != "guidance" or ref else "blocked",
            "message": message, "choices": choices, "protocol": ref,
            "observation_question": question, "observation_options": observation_choices(s, question) if question else [],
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
            # Danger or any new observation halts guidance pending explicit confirmation.
            # "repeat" is an explicit fixed command only.
            if t.value.casefold().strip() in ("répète", "repete", "repeat", "أعد", "عاود"):
                return {"session": s, "route": "resolve"}
            question = observation_question(s)
            answer = observation_answer(s, question, t.value) if question else None
            if answer is not None:
                setattr(s, question, answer)
                s.reported_fields.append(question)
                # Le bilan peut progresser, mais une fiche exige une nouvelle sélection explicite.
                return {"session": s, "route": "report"}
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
        scenario, method = classifier.classify(state["turn"].value)
        s.scenario = scenario if scenario in SCENARIOS else None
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
        return {"session": s, "response": public_view(s, state.get("protocol"))}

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
