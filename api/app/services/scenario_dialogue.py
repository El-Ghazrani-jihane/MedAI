"""Questions factuelles propres aux scénarios et orientation au régulateur.

Les fiches cliniques signées restent l'unique source des gestes exécutables.
Les liens publics sont des références de formation, jamais une sélection
de traitement. Aucun appel réseau ni génération LLM dans ce module.
"""
import re
from app.services.triage_nlp import key, UNCERTAIN, matches

CASE_FIELDS = {
    "can_speak": {
        "fr": "La personne arrive-t-elle à parler ?",
        "ar": "هل يستطيع الشخص الكلام؟",
        "darija": "واش المصاب قادر يهضر؟",
    },
    "can_cough": {
        "fr": "La personne arrive-t-elle à tousser ?",
        "ar": "هل يستطيع الشخص السعال؟",
        "darija": "واش المصاب قادر يكح؟",
    },
    "visible_wound": {
        "fr": "Le saignement provient-il d’une plaie visible ?",
        "ar": "هل يأتي النزيف من جرح ظاهر؟",
        "darija": "واش الدم كيخرج من جرح باين؟",
    },
    "bleeding_continues": {
        "fr": "Le saignement continue-t-il actuellement ?",
        "ar": "هل ما زال النزيف مستمراً؟",
        "darija": "واش الدم باقي كيخرج دابا؟",
    },
    "burn_chemical_electric": {
        "fr": "La brûlure est-elle liée à un produit chimique ou à l’électricité ?",
        "ar": "هل سبب الحرق مادة كيميائية أو الكهرباء؟",
        "darija": "واش الحرق سببو شي مادة كيميائية ولا الضو؟",
    },
    "burn_blisters": {
        "fr": "Voyez-vous des cloques sur la zone brûlée ?",
        "ar": "هل توجد فقاعات على الجلد المحروق؟",
        "darija": "واش كاينين نفاخات فالجلد المحروق؟",
    },
    "head_injury": {
        "fr": "Une chute ou un choc à la tête a-t-il été observé ?",
        "ar": "هل لوحظ سقوط أو ضربة على الرأس؟",
        "darija": "واش شفتو شي طيحة ولا ضربة فالراس؟",
    },
    "speech_difficulty": {
        "fr": "Une difficulté à parler est-elle observée ?",
        "ar": "هل توجد صعوبة في الكلام؟",
        "darija": "واش الهضرة صعيبة؟",
    },
    "face_asymmetry": {
        "fr": "Un côté du visage semble-t-il affaissé ?",
        "ar": "هل يبدو أحد جانبي الوجه متدلياً؟",
        "darija": "واش شي جهة فالوجه هابطة؟",
    },
    "arm_weakness": {
        "fr": "Une faiblesse d’un bras a-t-elle été remarquée ?",
        "ar": "هل لوحظ ضعف في إحدى الذراعين؟",
        "darija": "واش شي دراع ضعيف؟",
    },
}
# Specific questions first, age remains useful for clinical registry lookup.
# Preserve universal emergency screening in the unspecified-distress path.
SELF_CASE_FIELDS = {
    "can_speak": {"fr": "Arrivez-vous à parler ?", "ar": "هل تستطيع الكلام؟", "darija": "واش قادر تهضر؟"},
    "can_cough": {"fr": "Arrivez-vous à tousser ?", "ar": "هل تستطيع السعال؟", "darija": "واش قادر تكح؟"},
}
def question(field, language, subject):
    return (SELF_CASE_FIELDS.get(field, CASE_FIELDS[field]) if subject == "self" else CASE_FIELDS[field])[language]

ORDERS = {
    "arret_cardiaque": ("breathing_normal", "consciousness", "victim"),
    "etouffement": ("can_speak", "can_cough", "breathing_normal", "victim"),
    "hemorragie": ("bleeding_continues", "visible_wound", "victim", "consciousness", "breathing_normal"),
    "brulure": ("burn_chemical_electric", "burn_blisters", "victim"),
    "inconscience": ("breathing_normal", "consciousness", "head_injury", "victim"),
    "avc": ("speech_difficulty", "face_asymmetry", "arm_weakness", "victim"),
}

# Positive/negative statements are matched conservatively. Never infer
# breathing or consciousness from speech, nor a diagnosis from these facts.
CASE_PATTERNS = {
    "can_speak": {
        "non": (r"\b(?:n arrive (?:pas|plus) a parler|ne peut (?:pas|plus) parler|(?:ne )?parle (?:pas|plus)|impossible de parler|incapable de parler)\b",r"لا يستطيع الكلام|ما قادرش يهضر|ما كيقدرش يهضر"),
        "oui": (r"\b(?:il|elle|je) (?:parle|peut parler|arrive a parler)\b",r"يستطيع الكلام|كيقدر يهضر"),
    },
    "can_cough": {
        "non": (r"\b(?:n arrive (?:pas|plus) a tousser|ne peut (?:pas|plus) tousser|(?:ne )?tousse (?:pas|plus)|impossible de tousser)\b",r"لا يستطيع السعال|ما قادرش يكح|ما كيقدرش يكح"),
        "oui": (r"\b(?:il|elle|je) (?:tousse|peut tousser|arrive a tousser)\b",r"يستطيع السعال|كيقدر يكح"),
    },
    "visible_wound": {
        "non": (r"\b(?:aucune plaie visible|pas de plaie visible|je ne vois pas de plaie)\b",),
        "oui": (r"\b(?:plaie visible|je vois (?:la|une) plaie|le sang coule de la plaie)\b",),
    },
    "bleeding_continues": {
        "non": (r"\b(?:le saignement (?:s est arrete|a cesse)|ne saigne (?:pas|plus)|le sang ne coule plus)\b",r"توقف النزيف|الدم حبس"),
        "oui": (r"\b(?:saigne (?:encore|toujours|enormement|beaucoup)|le saignement continue|le sang (?:coule|continue de couler)|perd beaucoup de sang)\b",r"النزيف مستمر|الدم باقي كيخرج"),
    },
    "burn_chemical_electric": {
        "non": (r"\b(?:eau bouillante|eau chaude|huile chaude|avec le feu|par la vapeur)\b",),
        "oui": (r"\b(?:brulure (?:chimique|electrique)|par (?:un produit chimique|l electricite)|contact avec (?:un produit chimique|l electricite))\b",),
    },
    "burn_blisters": {
        "non": (r"\b(?:pas de cloques|sans cloques|aucune cloque)\b",r"لا توجد فقاعات|ما كايناش نفاخات"),
        "oui": (r"\b(?:des cloques|une cloque|il y a des cloques)\b",r"توجد فقاعات|كاينين نفاخات"),
    },
    "head_injury": {
        "non": (r"\b(?:pas de chute|aucune chute|pas de choc a la tete)\b",),
        "oui": (r"\b(?:a heurte la tete|a recu un coup a la tete|s est cogne la tete|a chute|est tombe|est tombee)\b",),
    },
    "speech_difficulty": {
        "non": (r"\b(?:parle normalement|pas de difficulte a parler)\b",r"يتكلم بشكل طبيعي"),
        "oui": (r"\b(?:du mal a parler|difficultes? a parler|n arrive (?:pas|plus) a parler|ne peut (?:pas|plus) parler|parole (?:troublee|difficile))\b",r"صعوبة في الكلام|ما قادرش يهضر"),
    },
    "face_asymmetry": {
        "non": (r"\b(?:visage symetrique|pas de visage affaisse)\b",),
        "oui": (r"\b(?:visage (?:est )?affaisse|un cote du visage (?:est )?affaisse|bouche (?:est )?de travers)\b",r"تدلي الوجه|الوجه معوج"),
    },
    "arm_weakness": {
        "non": (r"\b(?:pas de faiblesse (?:d un|du) bras|les deux bras bougent normalement)\b",),
        "oui": (r"\b(?:faiblesse (?:d un|du) bras|bras (?:est )?faible|n arrive (?:pas|plus) a bouger (?:le|un) bras)\b",r"ضعف في الذراع|الدراع ضعيف"),
    },
}

def answer(field, text):
    if field not in CASE_PATTERNS or matches(text, UNCERTAIN):
        return None
    value = key(text)
    # Hypotheticals, questions and quotations must not pre-fill observations.
    if "?" in text or re.search(r"\b(?:est ce que|et si|imaginons|supposons|comment|pourquoi)\b", value):
        return None
    patterns = CASE_PATTERNS[field]
    no = any(re.search(p, value) for p in patterns["non"])
    remainder = value
    for p in patterns["non"]:
        remainder = re.sub(p, " ", remainder)
    yes = any(re.search(p, remainder) for p in patterns["oui"])
    if no == yes:
        return None
    return "non" if no else "oui"


# Reporting / orientation, not a treatment protocol. Each source supports
# the relevant observations and is offered as general reading only.
REFERENCES = {
    "arret_cardiaque": ("British Red Cross", "https://www.redcross.org.uk/first-aid/learn-first-aid/unresponsive-and-not-breathing"),
    "etouffement": ("British Red Cross", "https://www.redcross.org.uk/first-aid/learn-first-aid/choking"),
    "hemorragie": ("British Red Cross", "https://www.redcross.org.uk/first-aid/learn-first-aid/bleeding-heavily"),
    "brulure": ("NHS", "https://www.nhs.uk/conditions/burns-and-scalds/"),
    "inconscience": ("British Red Cross", "https://www.redcross.org.uk/first-aid/learn-first-aid/unresponsive-and-breathing"),
    "avc": ("American Stroke Association", "https://www.stroke.org/en/help-and-support/resource-library/lets-talk-about-stroke/stroke-tia-and-warning-signs"),
}
CASE_ADVICE = {
    "arret_cardiaque": {
        "fr": "Signalez en priorité au régulateur toute absence de réponse ou de respiration normale. Demandez un guidage immédiat pour la situation.",
        "ar": "أبلغ المجيب أولاً عن أي غياب للاستجابة أو التنفس الطبيعي. اطلب إرشاداً فورياً للحالة.",
        "darija": "قول للإسعاف أول حاجة إلا المصاب ما كيجاوبش ولا النفس ماشي عادي، وطلب منو التوجيه دابا.",
    },
    "etouffement": {
        "fr": "Précisez aux secours si la personne ne peut plus parler, tousser ou respirer. Indiquez ce qu’elle mangeait ou avalait si vous le savez.",
        "ar": "وضح للطوارئ إن كان الشخص لا يستطيع الكلام أو السعال أو التنفس. اذكر ما كان يأكله أو يبتلعه إن عرفت.",
        "darija": "قول للإسعاف واش المصاب ما بقاش قادر يهضر ولا يكح ولا يتنفس، وشنو كان كياكل إلا كنت عارف.",
    },
    "hemorragie": {
        "fr": "Indiquez aux secours où se trouve la plaie, comment elle est survenue, et si le sang continue à couler. Signalez immédiatement tout changement d’état.",
        "ar": "أخبر الطوارئ بمكان الجرح وسبب حدوثه وهل النزيف مستمر، وأبلغ عن أي تغير في الحالة.",
        "darija": "قول للإسعاف فين كاين الجرح وكيفاش وقع وواش الدم باقي كيخرج، وخبرهم إلا تبدلات الحالة.",
    },
    "brulure": {
        "fr": "Indiquez la cause de la brûlure, la partie du corps touchée et son étendue, ainsi que la présence éventuelle de cloques. Précisez notamment toute origine chimique ou électrique au professionnel de santé.",
        "ar": "اذكر سبب الحرق والجزء المصاب من الجسم ومدى انتشاره وأي فقاعات ظاهرة، ووضح للمختص خصوصاً إن كان السبب كيميائياً أو كهربائياً.",
        "darija": "قول شنو سبب الحرق وفين جا وشحال من الجلد تحرق وواش كاينين نفاخات، ووضح للمختص خصوصاً إلا كان بسبب مادة كيميائية ولا الضو.",
    },
    "inconscience": {
        "fr": "Précisez si la personne répond et respire normalement, ainsi que toute chute ou choc observé. Signalez immédiatement si sa respiration change.",
        "ar": "وضح إن كان الشخص يستجيب ويتنفس بشكل طبيعي وأي سقوط أو صدمة لوحظت. أبلغ فوراً عن أي تغير في التنفس.",
        "darija": "قول واش المصاب كيجاوب وكيتنفس عادي وواش طاح ولا تضرب. خبر الإسعاف دابا إلا تبدل النفس.",
    },
    "avc": {
        "fr": "Notez l’heure à laquelle les premiers signes sont apparus, si vous la connaissez, et communiquez-la aux secours avec les signes du visage, du bras et de la parole. N’attendez pas la fin des questions.",
        "ar": "سجل وقت ظهور العلامات الأولى إن كان معروفاً وأخبر الطوارئ به وبعلامات الوجه والذراع والكلام. لا تنتظر نهاية الأسئلة.",
        "darija": "سجل فوقاش بانو العلامات الأولى إلا كنت عارف، وقول للإسعاف ديال الوجه والدراع والهضرة. ما تسناش حتى تسالي الأسئلة.",
    },
}

def case_advice(scenario, language):
    return CASE_ADVICE.get(scenario, {}).get(language, "")


def case_details(state):
    return [{"field": field, "question": question(field, state.language, state.subject), "answer": state.case_observations[field]}
            for field in ORDERS.get(state.scenario, ()) if field in state.case_observations]


def case_reference(scenario):
    source = REFERENCES.get(scenario)
    return {"name": source[0], "url": source[1]} if source else None

CASE_LIMIT = {
    "fr": "Le régulateur vous indique les gestes adaptés ; MedAI ne peut pas remplacer une fiche clinique approuvée.",
    "ar": "المجيب يحدد الإجراءات المناسبة؛ لا يمكن لـ MedAI أن يحل محل بطاقة إسعاف معتمدة.",
    "darija": "الإسعاف غادي يقول ليك شنو تدير؛ MedAI ما كيقدرش يعوض بطاقة مصادق عليها.",
}
