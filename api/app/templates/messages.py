"""Phrases fixes non cliniques, pas de génération par le LLM."""
EMERGENCY = [
    {"number": "141", "labels": {"fr": "SAMU", "ar": "الإسعاف الطبي", "darija": "SAMU"}},
    {"number": "15", "labels": {"fr": "Protection civile", "ar": "الوقاية المدنية", "darija": "الوقاية المدنية"}},
    {"number": "112", "labels": {"fr": "Urgence mobile (police/gendarmerie)", "ar": "طوارئ الهاتف المحمول", "darija": "طوارئ الهاتف"}},
]
MESSAGES = {
    "fr": {
        "welcome": "Appelez les secours maintenant, mettez le téléphone en haut-parleur et suivez le régulateur.",
        "clarify": "Quel type de situation observez-vous ? Si vous doutez, restez en ligne avec les secours.",
        "blocked": "Restez en contact avec les secours : suivez les instructions du régulateur. Je peux vous aider à transmettre votre bilan.",
        "complete": "Restez en ligne avec les secours. Votre bilan peut être transmis au régulateur.",
        "confirm": "Utilisez les boutons pour confirmer votre réponse. Ne devinez pas si vous avez un doute.",
        "unavailable": "Le service est indisponible. Appelez les secours et suivez leurs instructions.",
    },
    "ar": {
        "welcome": "اتصل بالطوارئ الآن، شغّل مكبر الصوت واتبع تعليمات المجيب.",
        "clarify": "ما نوع الحالة التي تلاحظها؟ إذا كنت غير متأكد فابق على اتصال بالطوارئ.",
        "blocked": "ابق على اتصال بالطوارئ واتبع تعليمات المجيب. يمكنني مساعدتك في نقل ملخص الحالة.",
        "complete": "ابق على اتصال بالطوارئ. يمكنك نقل ملخص الحالة للمجيب.",
        "confirm": "استخدم الأزرار لتأكيد الإجابة. لا تخمّن إذا كنت غير متأكد.",
        "unavailable": "الخدمة غير متاحة. اتصل بالطوارئ واتبع تعليماتهم.",
    },
    "darija": {
        "welcome": "عيط للإسعاف دابا، دير الهاتف فالسبيكر وتبع تعليمات اللي جاوبك.",
        "clarify": "شنو الحالة اللي كتشوف؟ إلا ما كنتيش متأكد بقى مع الإسعاف فالتليفون.",
        "blocked": "بقى مع الإسعاف وتبع تعليماتهم. نقدر نعاونك تعطيهم ملخص الحالة.",
        "complete": "بقى مع الإسعاف فالتليفون. تقدر تعطيهم ملخص الحالة.",
        "confirm": "استعمل الأزرار باش تأكد الجواب. إلا كنت شاك ما تخمنش.",
        "unavailable": "الخدمة ما خداماش. عيط للإسعاف وتبع تعليماتهم.",
    },
}
LABELS = {
    "fr": ["Arrêt cardiaque", "Étouffement", "Hémorragie", "Brûlure", "Inconscience", "AVC"],
    "ar": ["توقف القلب", "اختناق", "نزيف", "حروق", "فقدان الوعي", "سكتة دماغية"],
    "darija": ["القلب وقف", "شرق", "الدم بزاف", "تحرق", "ما واعيش", "جلطة"],
}

# Questions de recueil du bilan, jamais des gestes ni un diagnostic.
QUESTIONS = {
    "fr": {"victim": "La personne est-elle adulte, enfant ou nourrisson ?",
           "consciousness": "La personne répond-elle ?",
           "breathing_normal": "La personne respire-t-elle normalement ?"},
    "ar": {"victim": "هل المصاب بالغ أم طفل أم رضيع؟",
           "consciousness": "هل يستجيب المصاب؟",
           "breathing_normal": "هل يتنفس المصاب بشكل طبيعي؟"},
    "darija": {"victim": "واش المصاب كبير ولا طفل ولا رضيع؟",
               "consciousness": "واش المصاب كيجاوب؟",
               "breathing_normal": "واش المصاب كيتنفس عادي؟"},
}
OBS_LABELS = {
    "fr": {"adulte": "Adulte", "enfant": "Enfant", "nourrisson": "Nourrisson", "oui": "Oui", "non": "Non", "inconnu": "Je ne sais pas"},
    "ar": {"adulte": "بالغ", "enfant": "طفل", "nourrisson": "رضيع", "oui": "نعم", "non": "لا", "inconnu": "لا أعرف"},
    "darija": {"adulte": "كبير", "enfant": "طفل", "nourrisson": "رضيع", "oui": "آه", "non": "لا", "inconnu": "ما عارفش"},
}
SUGGESTED = {
    "fr": "Situation possible : {scenario}. Est-ce bien ce que vous observez ? Répondez oui ou non, à l’écrit ou à la voix.",
    "ar": "الحالة المحتملة: {scenario}. هل هذا ما تلاحظه؟ أجب بنعم أو لا كتابةً أو صوتًا.",
    "darija": "الحالة المحتملة: {scenario}. واش هادي هي الحالة اللي كتشوف؟ جاوب آه ولا لا بالكتابة ولا بالصوت.",
}
OBS_NOTICE = {
    "fr": "",
    "ar": "",
    "darija": "",
}

REPORT_PREFIX = {"fr": "Bilan déclaré pour le régulateur :", "ar": "ملخص المعلومات المبلغ عنها للطوارئ:", "darija": "ملخص المعلومات اللي قلتي للإسعاف:"}

# Dialogue non clinique, entièrement déterministe. Les variantes sont des réponses
# explicites du témoin à une question précise, jamais des symptômes inférés.
CONFIRMATION = {
    "oui": ("oui", "oui c est ca", "oui exactement", "je confirme", "نعم", "نعم هذا صحيح", "آه", "ايه", "واخا"),
    "non": ("non", "non ce n est pas ca", "لا", "لا ماشي هادي"),
}
OBSERVATION_ALIASES = {
    "victim": {
        "adulte": ("c est un adulte", "c est une adulte", "il est adulte", "elle est adulte", "un adulte", "une adulte", "شخص بالغ", "راجل كبير", "مرا كبيرة"),
        "enfant": ("c est un enfant", "c est une enfant", "un enfant", "une enfant", "إنه طفل", "طفل صغير", "ولد صغير", "بنت صغيرة"),
        "nourrisson": ("c est un bebe", "un bebe", "c est un nourrisson", "رضيع صغير"),
        "inconnu": ("je ne sais pas son age", "لا أعرف عمره", "ما عارفش العمر"),
    },
    "consciousness": {
        "oui": ("il repond", "elle repond", "oui il repond", "oui elle repond", "il me repond", "elle me repond", "il repond a mes questions", "elle repond a mes questions", "oui il me repond", "oui elle me repond", "يستجيب", "نعم يستجيب", "كيجاوب", "آه كيجاوب"),
        "non": ("il ne repond pas", "elle ne repond pas", "non il ne repond pas", "non elle ne repond pas", "لا يستجيب", "ما كيجاوبش"),
        "inconnu": ("je ne sais pas", "je ne suis pas sur", "je ne suis pas sure", "لا أعرف", "ما عارفش"),
    },
    "breathing_normal": {
        "oui": ("il respire normalement", "elle respire normalement", "oui il respire normalement", "oui elle respire normalement", "يتنفس بشكل طبيعي", "كيتنفس عادي"),
        "non": ("il ne respire pas", "elle ne respire pas", "il ne respire pas normalement", "elle ne respire pas normalement", "non il ne respire pas normalement", "non elle ne respire pas normalement", "لا يتنفس", "ما كيتنفسش", "ما كيتنفسش عادي"),
        "inconnu": ("je ne sais pas", "je ne suis pas sur", "je ne suis pas sure", "لا أعرف", "ما عارفش"),
    },
}
CHAT_INTRO = {
    "fr": "Bonjour, je suis MedAI. Décrivez la situation avec vos propres mots. Je vous poserai des questions et préparerai un bilan pour les secours. En cas d'urgence, appelez-les maintenant.",
    "ar": "مرحبًا، أنا MedAI. صف الحالة بكلماتك. سأطرح عليك أسئلة وأعد ملخصًا للطوارئ. في حالة طارئة اتصل بهم الآن.",
    "darija": "سلام، أنا MedAI. وصف ليا الحالة بكلامك. غادي نسولك ونوجد ملخص للإسعاف. إلا كانت حالة طارئة عيط ليهم دابا.",
}

UNCLEAR_ANSWER = {
    "fr": "Je n’ai pas pu interpréter cette réponse avec certitude. Je ne vais pas deviner. ",
    "ar": "لم أفهم الإجابة بشكل مؤكد. لن أخمّن. ",
    "darija": "ما فهمتش الجواب بالضبط. ما غاديش نخمن. ",
}


CLASSIFICATION_FALLBACK = {
    "fr": "Je ne peux pas identifier la situation avec certitude pour le moment. Pouvez-vous décrire ce que vous voyez ou ce qui s’est passé ? N’attendez pas mon analyse pour appeler les secours.",
    "ar": "لم أتمكن من تحديد الحالة بشكل مؤكد الآن. هل يمكنك وصف ما تراه أو ما حدث؟ لا تنتظر التحليل للاتصال بالطوارئ.",
    "darija": "ما قدرتش نحدد الحالة بالضبط دابا. تقدر توصف ليا شنو وقع أو شنو كتشوف؟ ما تسناش التحليل باش تعيط للإسعاف.",
}


VOICE_CONFIRM = {
    "fr": "J’ai entendu : « {answer} ». Est-ce correct ? Vous pouvez dire oui ou non.",
    "ar": "سمعت: « {answer} ». هل هذا صحيح؟ يمكنك قول نعم أو لا.",
    "darija": "سمعت: « {answer} ». واش صحيح؟ تقدر تقول آه ولا لا.",
}
VOICE_RETRY = {
    "fr": "Confirmez par oui ou non pour éviter une erreur de transcription. ",
    "ar": "أكد بنعم أو لا لتجنب خطأ في التعرف على الصوت. ",
    "darija": "أكد بآه ولا لا باش ما يكونش غلط فالصوت. ",
}
