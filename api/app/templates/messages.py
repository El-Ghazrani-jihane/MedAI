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
        "blocked": "Transmettez ce bilan au régulateur maintenant. Cette situation nécessite une fiche de secours approuvée ; aucun geste automatique n'est disponible ici. Suivez ses instructions.",
        "complete": "Restez en ligne avec les secours. Votre bilan peut être transmis au régulateur.",
        "confirm": "Utilisez les boutons pour confirmer votre réponse. Ne devinez pas si vous avez un doute.",
        "unavailable": "Le service est indisponible. Appelez les secours et suivez leurs instructions.",
    },
    "ar": {
        "welcome": "اتصل بالطوارئ الآن، شغّل مكبر الصوت واتبع تعليمات المجيب.",
        "clarify": "ما نوع الحالة التي تلاحظها؟ إذا كنت غير متأكد فابق على اتصال بالطوارئ.",
        "blocked": "انقل الملخص إلى المجيب الآن. لا توجد تعليمات إسعاف معتمدة لهذه الحالة هنا. اتبع تعليماته.",
        "complete": "ابق على اتصال بالطوارئ. يمكنك نقل ملخص الحالة للمجيب.",
        "confirm": "استخدم الأزرار لتأكيد الإجابة. لا تخمّن إذا كنت غير متأكد.",
        "unavailable": "الخدمة غير متاحة. اتصل بالطوارئ واتبع تعليماتهم.",
    },
    "darija": {
        "welcome": "عيط للإسعاف دابا، دير الهاتف فالسبيكر وتبع تعليمات اللي جاوبك.",
        "clarify": "شنو الحالة اللي كتشوف؟ إلا ما كنتيش متأكد بقى مع الإسعاف فالتليفون.",
        "blocked": "قول هاد الملخص للإسعاف دابا. ما كايناش تعليمات مصادق عليها لهاد الحالة هنا. تبع تعليماتهم.",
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
    "fr": "Bonjour, je suis MedAI. Décrivez ce qui vous arrive ou ce qui arrive à une autre personne, avec vos propres mots. Je vous poserai des questions et préparerai un bilan pour les secours. En cas d'urgence, appelez-les maintenant.",
    "ar": "مرحبًا، أنا MedAI. صف ما يحدث لك أو لشخص آخر بكلماتك. سأطرح عليك أسئلة وأعد ملخصًا للطوارئ. في حالة طارئة اتصل بهم الآن.",
    "darija": "سلام، أنا MedAI. وصف ليا شنو واقع ليك ولا لشي واحد آخر بكلامك. غادي نسولك ونوجد ملخص للإسعاف. إلا كانت حالة طارئة عيط ليهم دابا.",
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


# Les formulations ci-dessous recueillent des faits et transmettent l'urgence.
# ERC Guidelines 2025 Adult BLS, pages PDF 22–24 (appel, conscience, respiration).
URGENT_ACK = {
    "fr": "Je prends cette situation au sérieux. Appelez les secours sans attendre et activez le haut-parleur. ",
    "ar": "آخذ هذه الحالة بجدية. اتصل بالطوارئ فورًا وشغّل مكبر الصوت. ",
    "darija": "هاد الحالة خاصها الاهتمام دابا. عيط للإسعاف بلا ما تسنى ودير السبيكر. ",
}
UNKNOWN_ACK = {
    "fr": "Je ne peux pas confirmer la cause avec certitude, mais je peux vous aider à transmettre les signes essentiels. ",
    "ar": "لا أستطيع تأكيد السبب، لكن يمكنني مساعدتك في نقل العلامات المهمة. ",
    "darija": "ما نقدرش نأكد السبب، ولكن نقدر نعاونك توصل العلامات المهمة. ",
}
TRIAGE_RETRY = {
    "fr": "Je comprends. Répondez seulement par oui, non ou « je ne sais pas » (pour l'âge, adulte, enfant ou nourrisson). ",
    "ar": "فهمت. أجب فقط بنعم أو لا أو لا أعرف (العمر: بالغ أو طفل أو رضيع). ",
    "darija": "فهمت. جاوب غير بآه ولا لا ولا ما عارفش (العمر: كبير ولا طفل ولا رضيع). ",
}
TRIAGE_SKIP = {
    "fr": "Je laisse cette information inconnue plutôt que de deviner. ",
    "ar": "سأترك هذه المعلومة غير معروفة بدل التخمين. ",
    "darija": "غادي نخلي هاد المعلومة مجهولة بلا ما نخمن. ",
}
TRIAGE_DONE = {
    "fr": "Transmettez ces observations au régulateur maintenant. Ne raccrochez pas ; suivez ses instructions. Vous pouvez préciser un signe ou consulter le bilan.",
    "ar": "انقل هذه المعلومات إلى المجيب الآن. ابق على اتصال واتبع تعليماته. يمكنك إضافة علامة أو قراءة الملخص.",
    "darija": "قول هاد المعلومات للإسعاف دابا. بقى معاه فالتليفون وتبع تعليماتو. تقدر تزيد علامة ولا تشوف الملخص.",
}
CRITICAL_REPORT = {
    "fr": "Dites immédiatement au régulateur que la personne ne répond pas ou que sa respiration n’est pas normale, selon ce que vous avez observé. ",
    "ar": "أخبر المجيب فورًا بعدم الاستجابة أو التنفس غير الطبيعي حسب ملاحظتك. ",
    "darija": "قول للإسعاف دابا واش المصاب ما كيجاوبش ولا النفس ديالو ماشي عادي، على حساب اللي شفتي. ",
}
GUIDANCE_OFFER = {
    "fr": "Une fiche approuvée correspond aux observations. Dites « démarrer le guidage » ou utilisez le bouton de démarrage.",
    "ar": "توجد بطاقة معتمدة توافق الملاحظات. قل « ابدأ الإرشاد » أو استخدم زر البدء.",
    "darija": "كاينة بطاقة مصادق عليها كتناسب المعلومات. قول « بدا التوجيه » ولا ضغط على زر البدء.",
}
GUIDANCE_START = {
    "fr": "Confirmez-vous que vous souhaitez démarrer cette fiche ? Répondez oui ou non.",
    "ar": "هل تؤكد بدء هذه البطاقة؟ أجب بنعم أو لا.",
    "darija": "واش كتأكد بغيتي تبدا هاد البطاقة؟ جاوب آه ولا لا.",
}
GUIDANCE_CHOICE = {
    "fr": "Choix entendu : « {answer} ». Confirmez par oui ou non.",
    "ar": "سمعت الخيار « {answer} ». أكد بنعم أو لا.",
    "darija": "سمعت الاختيار « {answer} ». أكد بآه ولا لا.",
}


SUBJECT_LABELS = {
    "fr": {"self":"Moi-même", "other":"Une autre personne", "unknown":"Je ne sais pas"},
    "ar": {"self":"أنا المصاب", "other":"شخص آخر", "unknown":"لا أعرف"},
    "darija": {"self":"أنا", "other":"شي واحد آخر", "unknown":"ما عارفش"},
}
SUBJECT_QUESTION = {
    "fr": "Cette situation vous concerne-t-elle vous-même ou une autre personne ? Vous pouvez répondre « moi-même » ou « une autre personne ».",
    "ar": "هل الحالة تخصك أنت أم شخصًا آخر؟ يمكنك الإجابة: أنا المصاب أو شخص آخر.",
    "darija": "هاد الحالة فيك نتا ولا فشي واحد آخر؟ جاوب: أنا ولا شي واحد آخر.",
}
SELF_QUESTIONS = {
    "fr": {"victim":"Êtes-vous adulte ou enfant ?", "breathing_normal":"Respirez-vous normalement ?"},
    "ar": {"victim":"هل أنت بالغ أم طفل؟", "breathing_normal":"هل تتنفس بشكل طبيعي؟"},
    "darija": {"victim":"واش نتا كبير ولا طفل؟", "breathing_normal":"واش كتنفس عادي؟"},
}
NEUTRAL_QUESTIONS = {
    "fr": {"victim":"Quel est le groupe d’âge de la personne concernée, si connu ?", "consciousness":"Une réponse aux sollicitations a-t-elle été observée ?", "breathing_normal":"La respiration est-elle déclarée normale ?"},
    "ar": {"victim":"ما الفئة العمرية للشخص المعني إن عُرفت؟", "consciousness":"هل لوحظت استجابة؟", "breathing_normal":"هل أُبلغ عن تنفس طبيعي؟"},
    "darija": {"victim":"شنو العمر ديال الشخص المعني إلا كان معروف؟", "consciousness":"واش تلاحظ شي تجاوب؟", "breathing_normal":"واش النفس عادي على حساب المعلومات؟"},
}
SELF_SUGGESTED = {
    "fr":"Situation possible : {scenario}. Est-ce bien ce que vous signalez pour vous-même ? Répondez oui ou non.",
    "ar":"الحالة المحتملة: {scenario}. هل هذا ما تبلغ عنه بشأن نفسك؟ أجب بنعم أو لا.",
    "darija":"الحالة المحتملة: {scenario}. واش هادي هي الحالة ديالك؟ جاوب آه ولا لا.",
}
SELF_CRITICAL = {
    "fr":"Signalez immédiatement au régulateur les difficultés que vous ressentez. ",
    "ar":"أخبر المجيب فورًا بالصعوبات التي تشعر بها. ",
    "darija":"قول للإسعاف دابا الصعوبات اللي كتحس بها. ",
}
SELF_BLOCKED = {
    "fr":"Communiquez vos observations aux secours. Je ne dispose pas ici d’une fiche approuvée applicable à l’auto-secours ; suivez le régulateur.",
    "ar":"انقل ما تشعر به للطوارئ. لا توجد بطاقة معتمدة ملائمة للإسعاف الذاتي هنا؛ اتبع المجيب.",
    "darija":"قول للإسعاف شنو كتحس به. ما كايناش بطاقة مصادق عليها مناسبة للإسعاف ديالك هنا؛ تبع تعليماتهم.",
}
ROLE_CHANGED = {
    "fr":"Pour éviter de mélanger deux personnes, je réinitialise les observations. ",
    "ar":"لتجنب خلط معلومات شخصين، سأعيد ضبط الملاحظات. ",
    "darija":"باش ما نخلطوش معلومات جوج أشخاص، غادي نعاود الملاحظات من الأول. ",
}
