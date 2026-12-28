"""LangGraph : une transition explicite par tour. Aucune boucle automatique."""
from __future__ import annotations
from datetime import datetime, timezone
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from app.schemas.agent import SessionState, Turn
from app.guardrails.protocols import Protocol, digest
from app.services.classifier import SCENARIOS, normalized, redact
import re
from app.services.triage_nlp import urgent_intent, explicit_observation, wants_guidance, detect_subject, subject_answer, self_observation, mixed_subjects
from app.templates.messages import SUBJECT_LABELS, SUBJECT_QUESTION, SELF_QUESTIONS, NEUTRAL_QUESTIONS, SELF_SUGGESTED, SELF_CRITICAL, SELF_BLOCKED, ROLE_CHANGED
from app.templates.messages import MESSAGES, EMERGENCY, LABELS, QUESTIONS, OBS_LABELS, SUGGESTED, OBS_NOTICE, REPORT_PREFIX, CONFIRMATION, OBSERVATION_ALIASES, CHAT_INTRO, UNCLEAR_ANSWER, CLASSIFICATION_FALLBACK, VOICE_CONFIRM, VOICE_RETRY, URGENT_ACK, UNKNOWN_ACK, TRIAGE_RETRY, TRIAGE_SKIP, TRIAGE_DONE, CRITICAL_REPORT, GUIDANCE_OFFER, GUIDANCE_START, GUIDANCE_CHOICE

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
    s.pending_guidance = None

def subject_question(s: SessionState):
    return s.subject == "unknown" and not s.subject_answered and (s.scenario_confirmed or s.triage or s.pending_subject is not None)


def question_text(s: SessionState, field):
    questions = SELF_QUESTIONS if s.subject == "self" else NEUTRAL_QUESTIONS if s.subject == "unknown" else QUESTIONS
    return questions[s.language][field]


def observation_question(s: SessionState):
    if s.mode != "blocked" or not (s.scenario_confirmed or s.triage) or subject_question(s) or s.pending_subject:
        return None
    if s.subject == "self":
        order = ("breathing_normal", "victim") if s.triage else ("victim", "breathing_normal")
    elif s.subject == "unknown":
        # Après « je ne sais pas », recueillir uniquement des faits neutres.
        order = ("victim", "breathing_normal")
    else:
        order = ("consciousness", "breathing_normal", "victim") if s.triage else ("victim", "consciousness", "breathing_normal")
    return next((key for key in order
                 if key not in s.reported_fields and key not in s.unanswered_fields and getattr(s, key) == "inconnu"), None)


def relevant_fields(s):
    return ("victim", "breathing_normal") if s.subject != "other" else ("victim", "consciousness", "breathing_normal")


def observation_choices(s: SessionState, key: str):
    values = (("adulte", "enfant", "inconnu") if s.subject == "self" else ("adulte", "enfant", "nourrisson", "inconnu")) if key == "victim" else ("oui", "non", "inconnu")
    return [{"id": value, "label": OBS_LABELS[s.language][value]} for value in values]

def observation_answer(s: SessionState, key: str, text: str):
    # Réponses courtes et non ambiguës uniquement, jamais une déduction clinique.
    n = " ".join(normalized(text).split())
    detected = detect_subject(text)
    if detected and s.subject != "unknown" and detected != s.subject:
        return None
    if s.subject == "self" and key == "consciousness":
        return None
    for choice in observation_choices(s, key):
        value = choice["id"]
        accepted = {value, *(OBS_LABELS[lang][value] for lang in OBS_LABELS)}
        if s.subject == "other":
            accepted.update(OBSERVATION_ALIASES.get(key, {}).get(value, ()))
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
        if len(hits) == 1 and not (s.subject == "self" and hits[0] == "nourrisson") and not re.search(r"\b(peut etre|pas|ou|incertain|doute|probablement|لا|ولا)\b", n):
            return hits[0]
    return self_observation(key,text) if s.subject == "self" else explicit_observation(key, text) if s.subject == "other" else None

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
    if s.mode == "guidance" and protocol is not None and s.step_id and s.pending_subject is None:
        step = protocol.step(s.step_id)
        message = step.text[s.language]
        choices = [{"id": c.id, "label": c.labels[s.language]} for c in step.choices]
        ref = {"fiche_id": protocol.fiche_id, "version": protocol.version,
               "step_id": step.id, "digest": digest(protocol),
               "has_audio": s.language in step.audio, "metronome_bpm": step.metronome_bpm,
               "sources": [{"page": r.page, "chunk_id": str(r.chunk_id), "source_sha256": r.source_sha256} for r in step.sources]}
    elif s.mode == "guidance":
        message = MESSAGES[s.language]["blocked"]
    available = bool(protocol and s.mode == "blocked" and s.scenario_confirmed and protocol.applicable(s))
    pending = s.pending_guidance if protocol and s.pending_guidance and s.pending_guidance.get("digest") == digest(protocol) else None
    question = observation_question(s)
    asking_subject = subject_question(s)
    if s.pending_subject is not None:
        message = VOICE_CONFIRM[s.language].format(answer=SUBJECT_LABELS[s.language][s.pending_subject])
    elif asking_subject:
        message = (URGENT_ACK if s.classification == "distress" else UNKNOWN_ACK)[s.language] + SUBJECT_QUESTION[s.language]
    elif pending and pending["kind"] == "start":
        message = GUIDANCE_START[s.language]
    elif pending and pending["kind"] == "choice" and ref:
        choice = next((c for c in protocol.step(s.step_id).choices if c.id == pending.get("choice_id")), None)
        if choice:
            message = GUIDANCE_CHOICE[s.language].format(answer=choice.labels[s.language])
            ref["has_audio"] = False
            ref["metronome_bpm"] = None
            choices = []
    elif question:
        if s.pending_observation and s.pending_observation.get("key") == question:
            message = VOICE_CONFIRM[s.language].format(answer=OBS_LABELS[s.language][s.pending_observation["value"]])
        else:
            message = question_text(s, question)
            if s.triage and not s.reported_fields and not s.unanswered_fields:
                message = (URGENT_ACK if s.classification == "distress" else UNKNOWN_ACK)[s.language] + message
            elif s.triage and (s.consciousness == "non" or s.breathing_normal == "non"):
                message = (SELF_CRITICAL if s.subject == "self" else CRITICAL_REPORT)[s.language] + message
    elif available:
        message = GUIDANCE_OFFER[s.language]
    elif s.mode == "blocked" and (s.scenario_confirmed or s.triage):
        # Synthèse déterministe des réponses déclarées, pas de diagnostic.
        lines = [REPORT_PREFIX[s.language]]
        for key in relevant_fields(s):
            lines.append(question_text(s,key) + " " + OBS_LABELS[s.language][getattr(s, key)])
        message = "\n".join(lines + ["", SELF_BLOCKED[s.language] if s.subject == "self" else TRIAGE_DONE[s.language] if s.triage else MESSAGES[s.language]["blocked"]])
    elif s.mode == "clarify" and s.scenario and not s.scenario_confirmed:
        message = (SELF_SUGGESTED if s.subject == "self" else SUGGESTED)[s.language].format(scenario=LABELS[s.language][SCENARIOS.index(s.scenario)])
    elif s.mode == "clarify" and s.classification in ("timeout", "busy", "unavailable"):
        message = CLASSIFICATION_FALLBACK[s.language]
    if s.mode in ("clarify", "welcome") and s.reported_fields:
        lines = [REPORT_PREFIX[s.language]] + [
            question_text(s,key) + " " + OBS_LABELS[s.language][getattr(s,key)]
            for key in s.reported_fields if key in relevant_fields(s)]
        message = "\n".join(lines + ["", message])
    return {"session_id": s.id, "revision": s.revision, "language": s.language, "conversation_title":s.conversation_title,
            "mode": s.mode if s.mode != "guidance" or ref else "blocked",
            "message": message, "choices": choices, "protocol": ref,
            "observation_question": question,
            "subject": s.subject, "subject_question": asking_subject,
            "subject_confirmation": s.pending_subject is not None,
            "subject_options": ([{"id": v, "label": SUBJECT_LABELS[s.language][v]} for v in ("self","other","unknown")] if asking_subject and s.pending_subject is None else []),
            "subject_answered": s.subject_answered,
            "voice_confirmation": bool(s.pending_observation),
            "urgent_triage": s.triage, "guidance_available": available, "guidance_confirmation": bool(pending),
            "observation_options": ([{"id": v, "label": OBS_LABELS[s.language][v]} for v in ("oui","non")] if s.pending_observation else observation_choices(s, question) if question else []),
            "observations": {"victim": s.victim, "consciousness": s.consciousness, "breathing_normal": s.breathing_normal, "circumstances": s.circumstances},
            "scenario": s.scenario, "scenario_confirmed": s.scenario_confirmed,
            "classification": s.classification, "scenario_options": options,
            "emergency": [{"number": item["number"], "label": item["labels"][s.language]} for item in EMERGENCY],
            "call_confirmed": s.call_confirmed, "victim": s.victim,
            "location": s.location, "notice": "prototype_non_clinique" if not ref else "approved_protocol"}

def build_graph(classifier, registry):
    def begin_triage(s, text, method):
        reset_guidance(s)
        s.mode = "blocked"
        s.triage = True
        s.scenario = None
        s.scenario_confirmed = False
        s.classification = method
        s.triage_retries = 0
        if not s.circumstances:
            s.circumstances = redact(text)[:250]

    def after_observation(s):
        s.triage_retries = 0
        # Deux observations déclarées peuvent orienter la recherche, sans diagnostic.
        # Toujours proposer et demander une confirmation, jamais déclencher une fiche.
        if s.subject == "other" and s.triage and not observation_question(s) and s.consciousness == "non" and s.breathing_normal == "non":
            s.triage = False
            s.scenario = "arret_cardiaque"
            s.scenario_confirmed = False
            s.classification = "declared_observations"
            s.mode = "clarify"
            return "report"
        return "resolve" if s.scenario_confirmed else "report"

    def record_observation(s, key, answer):
        setattr(s, key, answer)
        if key not in s.reported_fields:
            s.reported_fields.append(key)
        if key in s.unanswered_fields:
            s.unanswered_fields.remove(key)

    def set_subject(s, subject):
        # Une nouvelle personne ne doit jamais hériter des observations ou
        # des étapes d'une autre. Une première précision conserve le scénario.
        changed = s.subject != subject
        previous_known = s.subject != "unknown" or s.subject_answered
        s.pending_subject = None
        if changed:
            reset_guidance(s)
            s.victim = s.consciousness = s.breathing_normal = "inconnu"
            s.reported_fields = []
            s.unanswered_fields = []
            s.confirmed_steps = []
            s.triage_retries = 0
            if previous_known:
                s.scenario = None
                s.scenario_confirmed = False
                s.circumstances = ""
                s.triage = True
            s.mode = "blocked" if s.scenario_confirmed or s.triage else "welcome"
        s.subject = subject
        s.subject_answered = True
        return changed and previous_known

    def route(state):
        s = state["session"].model_copy(deep=True)
        t = state["turn"]
        if t.kind == "call_confirm":
            s.call_confirmed = True
            s.called_at = s.called_at or now()
            return {"session": s, "route": "resolve"}
        if t.kind == "subject":
            changed = set_subject(s,t.value)
            return {"session":s, "route":"resolve" if s.scenario_confirmed else "report",
                    "response_prefix":ROLE_CHANGED[s.language] if changed else ""}
        if t.kind == "text":
            if s.pending_subject is not None:
                confirmation = explicit_confirmation(t.value)
                if confirmation == "oui":
                    changed = set_subject(s,s.pending_subject)
                    return {"session":s,"route":"resolve" if s.scenario_confirmed else "report","response_prefix":ROLE_CHANGED[s.language] if changed else ""}
                if confirmation == "non":
                    s.pending_subject = None
                    return {"session":s,"route":"report"}
                s.pending_subject = None
            declared = subject_answer(t.value)
            detected = detect_subject(t.value)
            if mixed_subjects(t.value):
                changed = set_subject(s,"unknown")
                begin_triage(s,t.value,"unknown")
                s.subject_answered=False
                s.circumstances=redact(t.value)[:250]
                return {"session":s,"route":"report","response_prefix":ROLE_CHANGED[s.language] if changed else ""}
            if subject_question(s) or declared in ("self","other"):
                value = declared or detected
                if value is None:
                    # Une réponse ambiguë ne doit pas devenir un geste.
                    return {"session":s,"route":"report"}
                if t.input_source == "voice":
                    s.pending_subject = value
                    return {"session":s,"route":"report"}
                changed = set_subject(s,value)
                if declared is not None:
                    return {"session":s,"route":"resolve" if s.scenario_confirmed else "report","response_prefix":ROLE_CHANGED[s.language] if changed else ""}
                # Une description complète peut préciser à la fois la personne
                # et un nouveau scénario (pas seulement répondre à la question).
                s.circumstances=redact(t.value)[:250]
            if s.subject == "unknown" and not s.subject_answered and detected and t.input_source == "text":
                set_subject(s,detected)
            elif detected and s.subject != "unknown" and s.subject != detected:
                # Changement de sujet apparent : aucun geste ni transfert
                # automatique des données ; demander une nouvelle déclaration.
                set_subject(s,"unknown")
                s.subject_answered=False
                s.triage=True
                s.mode="blocked"
                s.circumstances=redact(t.value)[:250]
                return {"session":s,"route":"report","response_prefix":ROLE_CHANGED[s.language]}
            if s.pending_guidance or s.mode == "guidance" or wants_guidance(t.value):
                return {"session": s, "route": "resolve"}
            if s.pending_observation:
                p = s.pending_observation
                confirmation = explicit_confirmation(t.value)
                if confirmation == "oui":
                    s.pending_observation = None
                    if observation_question(s) == p["key"]:
                        record_observation(s, p["key"], p["value"])
                    return {"session": s, "route": after_observation(s)}
                if confirmation == "non":
                    s.pending_observation = None
                    return {"session": s, "route": "report"}
                s.pending_observation = None
            if t.value.casefold().strip() in ("répète", "repete", "repeat", "أعد", "عاود"):
                return {"session": s, "route": "resolve"}
            if s.mode == "clarify" and s.scenario and not s.scenario_confirmed:
                confirmation = explicit_confirmation(t.value)
                if confirmation == "oui":
                    s.scenario_confirmed = True
                    return {"session": s, "route": "resolve"}
                if confirmation == "non":
                    begin_triage(s, t.value, "unknown")
                    return {"session": s, "route": "report"}
            question = observation_question(s)
            answer = observation_answer(s, question, t.value) if question else None
            if answer is not None:
                if t.input_source == "voice":
                    s.pending_observation = {"key": question, "value": answer}
                    return {"session": s, "route": "report"}
                record_observation(s, question, answer)
                return {"session": s, "route": after_observation(s)}
            if question and s.triage and s.subject == "other" and t.input_source == "text":
                # Une autre observation explicitement formulée reste utile, sans
                # transformer la réponse à la mauvaise question en oui/non.
                other = next(((field, explicit_observation(field,t.value)) for field in
                              ("consciousness","breathing_normal") if field != question and
                              explicit_observation(field,t.value) is not None), None)
                if other and other[0] not in s.reported_fields:
                    record_observation(s, *other)
                    return {"session":s,"route":after_observation(s)}
            if urgent_intent(t.value) and not question:
                # Ne pas attendre Qwen pour une détresse non spécifiée. Si une
                # intention précise existe, le classifieur local reste prioritaire.
                from app.services.classifier import local_classification
                if local_classification(t.value) is None:
                    if not (s.triage and not observation_question(s)):
                        begin_triage(s, t.value, "distress")
                    return {"session": s, "route": "report"}
            if text_key(t.value) in {
                "bonjour", "salut", "salam", "سلام", "مرحبا", "bonjour medai", "merci", "شكرا", "شكرا بزاف", "qui es tu", "c est quoi medai", "comment utiliser medai", "comment ca marche",
                "bilan", "resume", "donne moi le bilan", "quel est le bilan",
                "que dois je faire", "que faire", "que puis je faire", "et maintenant", "j ai besoin d aide", "aide", "ساعدني", "شنو ندير", "ملخص الحالة",
            }:
                if not s.scenario_confirmed and not s.triage and not question and (s.mode != "welcome" or text_key(t.value) in {"que dois je faire","que faire","que puis je faire","aide","ساعدني","شنو ندير"}):
                    begin_triage(s, t.value, "unknown")
                return {"session": s, "route": "report"}
            if question and urgent_intent(t.value):
                # Répétition paniquée : une relance concrète ; pas de boucle LLM.
                return retry_triage(s, question)
            if not question and not s.triage:
                reset_guidance(s)
                s.scenario_confirmed = False
            return {"session": s, "route": "classify"}
        if t.kind == "scenario":
            reset_guidance(s)
            s.scenario = t.value if t.value in SCENARIOS else None
            s.scenario_confirmed = s.scenario is not None
            s.triage = False
            s.classification = "button"
            return {"session": s, "route": "resolve"}
        return {"session": s, "route": "resolve"}

    def retry_triage(s, question):
        s.triage_retries += 1
        if s.triage_retries >= 2:
            if question not in s.unanswered_fields:
                s.unanswered_fields.append(question)
            s.triage_retries = 0
            return {"session": s, "route": "report", "response_prefix": TRIAGE_SKIP[s.language]}
        return {"session": s, "route": "report", "response_prefix": (TRIAGE_RETRY if s.triage else UNCLEAR_ANSWER)[s.language]}

    def classify(state):
        s = state["session"]
        understand = getattr(classifier, "classify_interactive", classifier.classify)
        scenario, method = understand(state["turn"].value)
        question = observation_question(s)
        if question and (scenario not in SCENARIOS or scenario == s.scenario):
            return {**retry_triage(s, question), "protocol": None}
        if scenario not in SCENARIOS:
            if not s.triage:
                begin_triage(s, state["turn"].value, method)
            return {"session": s, "protocol": None}
        reset_guidance(s)
        s.triage = False
        s.scenario_confirmed = False
        s.scenario = scenario
        if not s.circumstances:
            s.circumstances = redact(state["turn"].value)[:250]
        s.classification = method
        s.mode = "clarify"
        return {"session": s, "protocol": None}

    def resolve(state):
        s, t = state["session"], state["turn"]
        if not s.scenario_confirmed or not s.scenario:
            return {"protocol": None}
        if s.subject == "unknown" or s.pending_subject is not None:
            reset_guidance(s)
            s.mode = "blocked"
            return {"session":s,"protocol":None}
        try:
            protocol = registry.find(s.scenario, s.victim, s.language, s.subject)
        except Exception:
            protocol = None
        if protocol is None or not protocol.applicable(s):
            reset_guidance(s)
            s.mode = "blocked"
            return {"session": s, "protocol": None}
        fingerprint = digest(protocol)
        if s.protocol_digest and (s.protocol_id != protocol.fiche_id or s.protocol_version != protocol.version or s.protocol_digest != fingerprint):
            reset_guidance(s)
            s.scenario_confirmed = False
            s.mode = "blocked"
            return {"session": s, "protocol": None}
        pending = s.pending_guidance
        if pending and pending.get("digest") != fingerprint:
            reset_guidance(s)
            s.mode = "blocked"
            return {"session":s,"protocol":None}
        if not s.protocol_digest:
            activate = t.kind == "scenario"
            if pending and pending.get("kind") == "start" and t.kind == "text":
                activate = explicit_confirmation(t.value) == "oui"
                s.pending_guidance = None
            elif t.kind == "text" and wants_guidance(t.value):
                if t.input_source == "voice":
                    s.pending_guidance = {"kind":"start","digest":fingerprint}
                else:
                    activate = True
            if not activate:
                s.mode = "blocked"
                return {"session": s, "protocol": protocol}
            s.pending_guidance = None
            s.protocol_id, s.protocol_version = protocol.fiche_id, protocol.version
            s.protocol_digest, s.step_id = fingerprint, protocol.initial_step
            s.mode = "guidance"
            return {"session": s, "protocol": protocol}
        if s.mode == "guidance":
            step = protocol.step(s.step_id)
            choice = None
            if pending and pending.get("kind") == "choice":
                if pending.get("step_id") != s.step_id:
                    reset_guidance(s)
                    s.mode = "blocked"
                    return {"session":s,"protocol":None}
                if t.kind == "text" and explicit_confirmation(t.value):
                    if explicit_confirmation(t.value) == "oui":
                        choice = next((c for c in step.choices if c.id == pending["choice_id"]), None)
                    s.pending_guidance = None
                    if not choice:
                        return {"session":s,"protocol":protocol}
                elif t.kind in ("call_confirm","repeat"):
                    return {"session":s,"protocol":protocol}
                else:
                    reset_guidance(s)
                    s.scenario_confirmed = False
                    s.mode = "blocked"
                    return {"session":s,"protocol":None}
            elif t.kind == "answer":
                choice = next((c for c in step.choices if c.id == t.value), None)
            elif t.kind == "text" and text_key(t.value) not in ("repete", "repeat", "اعد", "عاود"):
                matches = [c for c in step.choices if text_key(c.labels[s.language]) == text_key(t.value)]
                if len(matches) == 1:
                    choice = matches[0]
                    if t.input_source == "voice":
                        s.pending_guidance = {"kind":"choice","digest":fingerprint,"choice_id":choice.id,"step_id":s.step_id}
                        return {"session":s,"protocol":protocol}
                else:
                    begin_triage(s, t.value, "new_observation")
                    return {"session":s,"protocol":None}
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
