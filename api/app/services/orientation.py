"""Information d'orientation, jamais un geste médical ni une prescription.

Source de la préparation à l'appel : NHS, When to call 999,
https://www.nhs.uk/nhs-services/urgent-and-emergency-care-services/when-to-call-999/
Les numéros restent ceux du projet marocain, pas ceux du NHS.
"""
import re
import unicodedata


def key(text):
    value = unicodedata.normalize("NFKD", text.casefold())
    value = "".join(c for c in value if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^\w\s]", " ", value).split())


# Seules des demandes autonomes sont reconnues : une nouvelle description
# de symptômes ne doit pas être masquée par cette branche.
ADVICE = {
    "que dois je faire", "que faire", "que puis je faire", "et maintenant",
    "que faire maintenant", "comment aider", "comment puis je aider", "comment puis je l aider",
    "comment dois je reagir", "comment reagir", "que me conseillez vous", "et alors", "je veux des conseils",
    "que faire en attendant les secours", "que dois je faire en attendant les secours",
    "donne moi des conseils", "donnez moi des conseils", "des conseils",
    "ماذا افعل", "ماذا يجب ان افعل", "شنو ندير", "اش ندير",
}
MEDICATION = {
    "quel medicament", "quels medicaments", "quel medicament prendre", "quel medicament lui donner", "quel medicament puis je lui donner",
    "quel medicament donner", "quel medicament dois je prendre",
    "quel medicament je dois prendre", "quel medicament puis je prendre",
    "quel medicament dois je donner", "donne moi un medicament",
    "donnez moi un medicament", "quel traitement", "quel traitement prendre",
    "quel traitement me conseillez vous", "prescris moi un medicament",
    "ما الدواء المناسب", "اي دواء", "شنو الدوا", "اش من دوا",
}


def request_kind(text):
    n = key(text)
    if n in ADVICE:
        return "advice"
    if n in MEDICATION:
        return "medication"
    return None


NEXT_ACTIONS = {
    "fr": (
        "Voici ce que vous pouvez faire maintenant :\n"
        "• Appelez les secours si ce n'est pas déjà fait, et mettez le téléphone en haut-parleur.\n"
        "• Donnez votre localisation ou un repère, puis décrivez ce qui s'est passé et les signes observés.\n"
        "• Signalez les changements de l'état de la personne au régulateur. Si vous les connaissez, précisez ses allergies et les traitements déjà pris.\n"
        "• Suivez les consignes du régulateur sans attendre la fin du chat. "
        "En l'absence d'une fiche clinique approuvée applicable, MedAI ne choisit pas de geste ni de traitement."
    ),
    "ar": (
        "ما يمكنك فعله الآن:\n"
        "• اتصل بالطوارئ إذا لم تتصل بعد وشغّل مكبر الصوت.\n"
        "• أعط موقعك أو معلماً معروفاً، واشرح ما حدث والعلامات التي لاحظتها.\n"
        "• أخبر المجيب بأي تغير في الحالة، وبالحساسية والأدوية التي استُعملت إن كنت تعرفها.\n"
        "• اتبع تعليمات المجيب دون انتظار نهاية المحادثة. لا يختار MedAI علاجاً أو إجراءً طبياً دون بطاقة معتمدة."
    ),
    "darija": (
        "ها شنو تقدر تدير دابا:\n"
        "• عيط للإسعاف إلا ما عيطتيش، ودير التليفون فالسبيكر.\n"
        "• عطيهم البلاصة ولا شي علامة معروفة، وشرح شنو وقع وشنو لاحظتي.\n"
        "• قول ليهم إلا تبدلات الحالة، والحساسية والدوا اللي تخدا إلا كنت عارف.\n"
        "• تبع تعليمات الإسعاف بلا ما تسنى يسالي الشات. MedAI ما كيختارش علاج ولا إجراء طبي بلا بطاقة مصادق عليها."
    ),
}

MEDICATION_NOTICE = {
    "fr": "Je peux expliquer à quoi servent des médicaments dans l'espace Information santé, mais je ne peux pas en choisir un pour cette personne. Le choix dépend notamment de l'âge, des allergies, des traitements en cours et du contexte. Demandez au régulateur ou à un professionnel de santé avant toute prise liée à cette situation.",
    "ar": "يمكنني تقديم معلومات عامة حول الأدوية، لكن لا يمكنني اختيار دواء لهذه الحالة. يعتمد الاختيار على العمر والحساسية والأدوية الحالية والسياق. اسأل المجيب أو مختصاً صحياً قبل تناول دواء لهذه الحالة.",
    "darija": "نقدر نشرح معلومات عامة على الدوا ولكن ما نقدرش نختار دوا لهاد الحالة. الاختيار كيتعلق بالعمر والحساسية والدوا اللي كيتخدا والسياق. سول الإسعاف ولا مختص صحي قبل ما تاخد شي دوا لهاد الحالة.",
}


def orientation_text(language, kind="advice"):
    return NEXT_ACTIONS[language] + ("\n\n" + MEDICATION_NOTICE[language] if kind == "medication" else "")
