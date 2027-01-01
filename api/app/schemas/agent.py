"""Contrats d'API stricts : les messages ne peuvent pas injecter de consignes."""
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator

Language = Literal["fr", "ar", "darija"]
Scenario = Literal["arret_cardiaque", "etouffement", "hemorragie", "brulure", "inconscience", "avc"]
Victim = Literal["adulte", "enfant", "nourrisson", "inconnu"]
Answer = Literal["oui", "non", "inconnu"]
Subject = Literal["self", "other", "unknown"]
CaseField = Literal["can_speak", "can_cough", "bleeding_continues", "burn_chemical_electric",
                    "burn_blisters", "head_injury", "speech_difficulty", "face_asymmetry", "arm_weakness", "visible_wound"]
ObservationField = Literal["victim", "consciousness", "breathing_normal", "can_speak", "can_cough",
                           "bleeding_continues", "burn_chemical_electric", "burn_blisters", "head_injury",
                           "speech_difficulty", "face_asymmetry", "arm_weakness", "visible_wound"]

class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

class StartSession(StrictModel):
    language: Language = "fr"
    save_history: bool = False

class Turn(StrictModel):
    kind: Literal["text", "scenario", "answer", "subject", "repeat", "call_confirm"]
    value: str = Field(default="", max_length=1000)
    input_source: Literal["text", "voice"] = "text"
    revision: int = Field(ge=0)
    @model_validator(mode="after")
    def check(self):
        if self.kind in ("text", "scenario", "answer", "subject") and not self.value:
            raise ValueError("Une valeur est requise")
        if self.kind == "subject" and self.value not in ("self", "other", "unknown"):
            raise ValueError("Personne concernée invalide")
        if self.kind in ("repeat", "call_confirm") and self.value:
            raise ValueError("Ce bouton n'accepte aucune valeur")
        return self

class Position(StrictModel):
    latitude: float | None = Field(default=None, ge=-90, le=90, allow_inf_nan=False)
    longitude: float | None = Field(default=None, ge=-180, le=180, allow_inf_nan=False)
    accuracy_m: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    landmark: str = Field(default="", max_length=250)
    revision: int = Field(ge=0)
    @model_validator(mode="after")
    def check(self):
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("Les deux coordonnées sont nécessaires")
        if self.latitude is None and (not self.landmark or self.accuracy_m is not None):
            raise ValueError("Coordonnées ou repère requis")
        return self

class Observations(StrictModel):
    victim: Victim = "inconnu"
    consciousness: Answer = "inconnu"
    breathing_normal: Answer = "inconnu"
    circumstances: str = Field(default="", max_length=250)
    revision: int = Field(ge=0)

class SessionState(StrictModel):
    id: str
    created_at: str
    language: Language
    revision: int = 0
    conversation_title: str | None = Field(default=None, max_length=120)
    history_owner: str | None = None
    history_token_digest: str | None = None
    subject: Subject = "unknown"
    subject_answered: bool = False
    pending_subject: Subject | None = None
    triage: bool = False
    triage_seen: bool = False
    triage_retries: int = Field(default=0, ge=0, le=2)
    unanswered_fields: list[ObservationField] = Field(default_factory=list, max_length=13)
    case_observations: dict[CaseField, Answer] = Field(default_factory=dict, max_length=10)
    pending_guidance: dict | None = None
    pending_observation: dict | None = None
    scenario: Scenario | None = None
    classification: str = "none"
    scenario_confirmed: bool = False
    victim: Victim = "inconnu"
    consciousness: Answer = "inconnu"
    breathing_normal: Answer = "inconnu"
    circumstances: str = ""
    reported_fields: list[Literal["victim", "consciousness", "breathing_normal"]] = Field(default_factory=list, max_length=3)
    location: dict | None = None
    call_confirmed: bool = False
    called_at: str | None = None
    protocol_id: str | None = None
    protocol_version: str | None = None
    protocol_digest: str | None = None
    step_id: str | None = None
    confirmed_steps: list[dict] = Field(default_factory=list, max_length=100)
    mode: Literal["welcome", "clarify", "blocked", "guidance", "complete"] = "welcome"
