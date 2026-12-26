"""Détection locale de PII évidentes. Ni anonymisation exhaustive ni NER clinique."""
import re

PATTERNS = (
    ("EMAIL_ADDRESS", r"[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}", "[email]"),
    ("PHONE_NUMBER", r"(?<!\w)(?:\+?\d[\s().-]*){7,}(?!\w)", "[numero]"),
)

try:
    from presidio_analyzer import Pattern, PatternRecognizer
    RECOGNIZERS = [
        (PatternRecognizer(supported_entity=entity, patterns=[Pattern(name=entity, regex=pattern, score=1.0)]), entity, replacement)
        for entity, pattern, replacement in PATTERNS
    ]
except ImportError:
    # Le conteneur knowledge n'embarque pas le moteur d'analyse de l'API.
    RECOGNIZERS = []

def ready():
    return len(RECOGNIZERS) == len(PATTERNS)

def redact(text):
    # L'application ne charge ni modèle spaCy distant ni service cloud.
    # Les regex sont également utilisées comme filet de sécurité (mêmes règles).
    if ready():
        try:
            spans = []
            for recognizer, entity, replacement in RECOGNIZERS:
                spans.extend((r.start, r.end, replacement) for r in recognizer.analyze(text=text, entities=[entity]))
            right = len(text)
            for start, end, replacement in sorted(spans, reverse=True):
                if end <= right:
                    text = text[:start] + replacement + text[end:]
                    right = start
        except Exception:
            pass
    for _, pattern, replacement in PATTERNS:
        text = re.sub(pattern, replacement, text)
    return text
