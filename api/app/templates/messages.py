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
        "blocked": "Aucune fiche approuvée applicable. Restez en ligne avec les secours et suivez leurs instructions.",
        "complete": "Restez en ligne avec les secours. Votre bilan peut être transmis au régulateur.",
        "confirm": "Utilisez les boutons pour confirmer votre réponse. Ne devinez pas si vous avez un doute.",
        "unavailable": "Le service est indisponible. Appelez les secours et suivez leurs instructions.",
    },
    "ar": {
        "welcome": "اتصل بالطوارئ الآن، شغّل مكبر الصوت واتبع تعليمات المجيب.",
        "clarify": "ما نوع الحالة التي تلاحظها؟ إذا كنت غير متأكد فابق على اتصال بالطوارئ.",
        "blocked": "لا توجد بطاقة معتمدة لهذه الحالة. ابق على اتصال بالطوارئ واتبع تعليماتهم.",
        "complete": "ابق على اتصال بالطوارئ. يمكنك نقل ملخص الحالة للمجيب.",
        "confirm": "استخدم الأزرار لتأكيد الإجابة. لا تخمّن إذا كنت غير متأكد.",
        "unavailable": "الخدمة غير متاحة. اتصل بالطوارئ واتبع تعليماتهم.",
    },
    "darija": {
        "welcome": "عيط للإسعاف دابا، دير الهاتف فالسبيكر وتبع تعليمات اللي جاوبك.",
        "clarify": "شنو الحالة اللي كتشوف؟ إلا ما كنتيش متأكد بقى مع الإسعاف فالتليفون.",
        "blocked": "ما كايناش بطاقة مصادق عليها لهاد الحالة. بقى مع الإسعاف وتبع تعليماتهم.",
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
    "fr": "Situation possible : {scenario}. Confirmez le scénario avec le bouton correspondant. Ce n’est pas un diagnostic.",
    "ar": "الحالة المحتملة: {scenario}. أكّد اختيار الحالة بالزر المناسب. هذا ليس تشخيصًا.",
    "darija": "الحالة المحتملة: {scenario}. أكد الحالة بالزر المناسب. هاد الشي ماشي تشخيص.",
}
OBS_NOTICE = {
    "fr": "Aucun guidage clinique n’est actif. Pour préparer votre bilan aux secours : ",
    "ar": "لا توجد إرشادات طبية مفعّلة. لإعداد ملخص الحالة للطوارئ: ",
    "darija": "ما كاينش توجيه طبي مفعل. باش نوجدو ملخص الحالة للإسعاف: ",
}

REPORT_PREFIX = {"fr": "Bilan déclaré pour le régulateur :", "ar": "ملخص المعلومات المبلغ عنها للطوارئ:", "darija": "ملخص المعلومات اللي قلتي للإسعاف:"}
