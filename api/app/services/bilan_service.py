"""Bilan factuel : données déclarées uniquement, aucun diagnostic inféré."""
from datetime import datetime, timezone
from app.services.scenario_dialogue import case_details
def bilan(state):
    return {
        "session_id": state.id, "started_at": state.created_at,
        "generated_at": datetime.now(timezone.utc).isoformat(), "revision": state.revision,
        "subject": state.subject, "subject_confirmed": state.subject_answered and state.subject != "unknown",
        "reported_fields": state.reported_fields,
        "scenario_reported": state.scenario if state.scenario_confirmed else None,
        "victim": state.victim, "consciousness_reported": state.consciousness if state.subject == "other" else "inconnu",
        "breathing_normal_reported": state.breathing_normal,
        "circumstances_reported": state.circumstances,
        "case_observations": case_details(state) if state.scenario_confirmed else [],
        "location_reported": state.location,
        "call_confirmed": state.call_confirmed, "called_at": state.called_at,
        "confirmed_steps": state.confirmed_steps,
        "protocol_id": state.protocol_id, "protocol_version": state.protocol_version,
        "notice": "Informations déclarées par la personne concernée ou un témoin, sans diagnostic ni gestes présumés réalisés."
    }
