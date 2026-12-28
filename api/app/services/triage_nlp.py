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
    r"\b(ghadi ymout|ghadi imout|kaymout|kaymot|3afak|3awnouni|ghadi nmout|kanmout)\b",
    r"\b(je n arrive pas a respirer|j ai du mal a respirer|j ai des difficultes a respirer|je respire mal)\b",
    r"لا استطيع التنفس|اتنفس بصعوبه|ما قادرش نتنفس|غادي نموت",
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


# Le sujet est un fait linguistique, pas une observation médicale.
# Expressions fortes uniquement ; « je vois », « j'ai peur », « je pense »
# et une simple mention de la maladie ne suffisent pas à conclure.
SELF_PATTERNS = (
    r"\b(je (me suis brul\w*|me suis bless\w*|me suis coup\w*|saign\w*|suffoqu\w*|m etouff\w*|respire (?:mal|normalement|bien)|ne respire (?:pas|plus)(?: normalement)?|n arrive pas a respirer|vais mourir|suis en train de mourir|suis bless\w*|suis brul\w*|me sens (?:tres )?mal)|j ai (?:mal|une douleur|une brulure|du mal a respirer|des difficultes a respirer|perdu connaissance|une hemorragie)|je perds (?:beaucoup )?(?:du|de) sang|ma (?:main|jambe|tete|peau|levre|bouche|gorge) (?:saigne|brule))\b",
    r"انزف|انا اختنق|انا احترقت|حروق في يدي|اصبت بحرق|لا استطيع التنفس|اتنفس بصعوبه|ساموت|غادي نموت|كنشرق|كننزف|انا تحرقت|ما قادرش نتنفس|كيخرج ليا الدم",
    r"\b(kanzef|kanzaf|kanchreq|kanchre9|t7re9t|t7r9t|kanmout|ghadi nmout|ma 9adrach ntnafass)\b",
)
OTHER_PATTERNS = (
    r"\b(une personne|quelqu un|un homme|une femme|un enfant|un bebe|un nourrisson|la victime|le patient|la patiente|mon (?:pere|frere|ami|mari|fils|enfant|oncle|voisin)|ma (?:mere|soeur|amie|fille|femme|tante|voisine)|mes parents)\b",
    r"\b(il|elle) (?:est|ne |n |se |s |a |va |perd|saigne|respire|repond|suffoque|me repond|m a)\w*",
    r"هذا الشخص|هذه المراه|شخص امامي|ابي|امي|اخي|اختي|طفلي|هاد السيد|هاد الشخص|ما كيجاوبش|ما كيتنفسش|كيخرج ليه الدم|غادي يموت|كيشرق|يتنفس بشكل طبيعي",
    r"\b(ghadi ymout|kaymout|kaymot|kaytnf[e]?s?ch|kayn chi wa7d)\b",
)
def detect_subject(text):
    n=key(text)
    if n in ("un adulte","une adulte","un enfant","une enfant","un bebe","un nourrisson","c est un adulte","c est un enfant","c est un bebe","c est une enfant"):
        return None
    if re.match(r"^je suis (?:un |une )?(?:adulte|enfant|femme|homme)\b",n):
        return "self"
    own, other = matches(text, SELF_PATTERNS), matches(text, OTHER_PATTERNS)

    if own == other:
        return None
    return "self" if own else "other"

def mixed_subjects(text):
    return detect_subject(text) is None and matches(text,SELF_PATTERNS) and matches(text,OTHER_PATTERNS)

SUBJECT_ALIASES = {
    "self": ("self", "moi", "moi meme", "c est moi", "je suis la victime", "il s agit de moi", "moi je suis concerne", "انا", "انا المصاب", "نفسي", "ليا", "ana"),
    "other": ("other", "une autre personne", "autre personne", "quelqu un d autre", "un proche", "je suis temoin", "je suis un temoin", "c est quelqu un d autre", "شخص اخر", "شخص آخر", "شاهد", "شي واحد اخر", "شي حد اخر"),
    "unknown": ("unknown", "je ne sais pas", "je prefere ne pas preciser", "incertain", "لا اعرف", "ما عارفش"),
}
def subject_answer(text):
    n = key(text)
    for subject, aliases in SUBJECT_ALIASES.items():
        if n in {key(a) for a in aliases}:
            return subject
    return None

def self_observation(field, text):
    # Pas d'auto-évaluation de la conscience : elle reste non évaluée.
    if field != "breathing_normal" or matches(text, UNCERTAIN):
        return None
    n=matches(text,(r"\b(je (?:respire mal|ne respire pas normalement|ne respire plus normalement|n arrive pas a respirer)|j ai (?:du mal|des difficultes) a respirer)\b",r"لا استطيع التنفس|اتنفس بصعوبه|ما قادرش نتنفس|ما كنتنفسش عادي"))
    y=matches(text,(r"\bje respire (?:bien|normalement)\b",r"اتنفس بشكل طبيعي|كنتنفس عادي"))
    if n == y:
        return None
    return "non" if n else "oui"
