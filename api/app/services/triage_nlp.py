"""Intentions de détresse et observations explicites, sans diagnostic ni gestes."""
import re
from app.services.classifier import normalized

def key(text):
    return " ".join(normalized(text).split())

def matches(text, patterns):
    return any(re.search(pattern, key(text)) for pattern in patterns)

# Une urgence non spécifiée n'est PAS synonyme d'arrêt cardiaque.
DISTRESS = (
    r"\b(mourir|meurt|mourant\w*|mourrai\w*|urgence vitale|en danger|danger de mort|au secours|sos|panique|tres mal|va tres mal|a l agonie|agonis\w*|accident|effondr\w*|sauvez|aidez moi|aide moi|besoin d aide)\b",
    r"يموت|سيموت|في خطر|حالة طارئة|انقذوا|النجدة|غادي يموت|كيموت|مات لي|عيطو|محتاج مساعدة",
    r"\b(ghadi ymout|ghadi imout|kaymout|kaymot|3afak|3awnouni)\b",
)

def urgent_intent(text):
    return matches(text,DISTRESS)

# On ne transforme une affirmation en observation que si elle est explicite,
# sans contradiction, supposition ni hésitation.
UNCERTAIN = (r"\b(si|peut etre|je crois|je pense|probablement|il semble|j ai l impression|pas sur|pas sure|doute|ou bien|mais|parfois|pourtant|je ne sais pas)\b",
             r"ربما|اظن|اعتقد|لست متاكد|ما عارفش|يمكن|بحال الا")
NO = {
    "consciousness": (r"\b(ne re(pond|agit)\w* (pas|plus)|re(pond|agit)\w* pas|sans connaissance|inconscient\w*|aucune reaction)\b",r"لا يستجيب|فاقد الوعي|ما كيجاوبش|ما واعيش"),
    "breathing_normal": (r"\b(ne respire (pas|plus)|respire pas|respire plus$|respiration (anormale|irreguliere)|ne respire plus normalement|aucune respiration)\b",r"لا يتنفس|لا يتنفس بشكل طبيعي|تنفس غير طبيعي|ما كيتنفسش|ماشي عادي"),
}
YES = {
    "consciousness": (r"\b(il|elle|la personne|le monsieur|la dame) (me )?(repond|reagit)\b",r"\b(il est|elle est) conscient\w*\b",r"(^|\s)(نعم |هو )?يستجيب($|\s)|(^|\s)كيجاوب($|\s)"),
    "breathing_normal": (r"\b(il|elle|la personne) respire (bien|normalement)\b",r"يتنفس بشكل طبيعي|كيتنفس عادي"),
}
def explicit_observation(field,text):
    if field not in NO or matches(text,UNCERTAIN):
        return None
    n=matches(text,NO[field])
    # Supprimer les propositions négatives explicites avant recherche positive.
    remainder=key(text)
    for pattern in NO[field]:
        remainder=re.sub(pattern," ",remainder)
    y=matches(remainder,YES[field])
    if n and y:
        return None
    return "non" if n else "oui" if y else None

def reply_key(text):
    return key(text)

def wants_guidance(text):
    return key(text) in {
        "demarrer le guidage","demarre le guidage","commencer le guidage",
        "ابدأ الارشاد","بدا التوجيه","بدا الارشاد"
    }
