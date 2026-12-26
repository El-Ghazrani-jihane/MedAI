"""Bilan factuel : données déclarées uniquement, aucun diagnostic inféré."""
def bilan(state):
    return {
        "session_id": state.id, "started_at": state.created_at,
        "scenario_reported": state.scenario if state.scenario_confirmed else None,
        "victim": state.victim, "consciousness_reported": state.consciousness,
        "breathing_normal_reported": state.breathing_normal,
        "circumstances_reported": state.circumstances,
        "location_reported": state.location,
        "call_confirmed": state.call_confirmed, "called_at": state.called_at,
        "confirmed_steps": state.confirmed_steps,
        "protocol_id": state.protocol_id, "protocol_version": state.protocol_version,
        "notice": "Observations déclarées par le témoin, sans diagnostic ni gestes présumés réalisés."
    }
