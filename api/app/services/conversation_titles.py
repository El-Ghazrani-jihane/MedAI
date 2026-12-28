"""Titres d'interface déterministes et non diagnostiques, sans données identifiantes."""
import re
from app.services.classifier import normalized, rule_labels
from app.services.triage_nlp import urgent_intent

# Vocabulaire fermé : jamais de nom propre, d'adresse ou de texte utilisateur
# recopié dans le titre ou le nom du fichier.
FALLBACK = {"fr":"Demande de premiers secours","ar":"طلب مساعدة بالإسعافات الأولية","darija":"طلب المساعدة فالإسعاف"}
BASE = {
    "arret_cardiaque":("Absence de respiration signalée","توقف التنفس المبلغ عنه","التنفس ما كاينش حسب الإفادة"),
    "etouffement":("Étouffement signalé","اختناق مبلغ عنه","شرق حسب الإفادة"),
    "hemorragie":("Saignement signalé","نزيف مبلغ عنه","نزيف حسب الإفادة"),
    "brulure":("Brûlure signalée","حرق مبلغ عنه","حرق حسب الإفادة"),
    "inconscience":("Perte de connaissance signalée","فقدان الوعي المبلغ عنه","فقدان الوعي حسب الإفادة"),
    "avc":("Suspicion d’AVC","اشتباه في سكتة دماغية","اشتباه فجلطة دماغية"),
}
MORE = [
    (r"difficultes? (?:a respirer|respiratoires?)|du mal a respirer|n arrive pas a respirer|respire mal|ne respire (?:pas|plus) normalement|لا استطيع التنفس|اتنفس بصعوبه|ما قادرش نتنفس",("Difficultés respiratoires","صعوبة التنفس","صعوبة فالتنفس")),
    (r"\b(douleur (?:thoracique|a la poitrine)|mal (?:au thorax|a la poitrine)|oppression thoracique)\b|الم في الصدر|وجع فالصدر",("Douleur thoracique signalée","ألم في الصدر","وجع فالصدر")),
    (r"\b(douleur (?:abdominale|au ventre)|mal (?:au ventre|a l estomac)|maux de ventre)\b|الم في البطن|كرشي كتوجع",("Douleur abdominale signalée","ألم في البطن","وجع فالكرش")),
    (r"\b(mal a la tete|maux de tete|cephalee)\b|صداع|راسي كيوجع",("Mal de tête signalé","صداع مبلغ عنه","وجع فالراس")),
    (r"\b(fievre|temperature elevee)\b|حمى|سخانة",("Fièvre signalée","حمى مبلغ عنها","سخانة حسب الإفادة")),
    (r"\b(allergie|reaction allergique)\b|حساسيه",("Réaction allergique évoquée","حساسية محتملة","حساسية محتملة")),
    (r"\b(intoxication|empoisonnement)\b|تسمم",("Intoxication évoquée","تسمم محتمل","تسمم محتمل")),
    (r"\b(fracture|os casse)\b|كسر",("Fracture évoquée","كسر محتمل","كسر محتمل")),
    (r"\b(convulsion\w*|crise epileptique)\b|تشنجات",("Convulsions signalées","تشنجات مبلغ عنها","تشنجات حسب الإفادة")),
    (r"\b(noyade|noy\w*)\b|غرق",("Noyade évoquée","غرق محتمل","غرق محتمل")),
    (r"\b(malaise|vertige\w*|tete qui tourne|me sens mal|me sens tres mal)\b|دوخه|دوار|راسي كيدور",("Malaise signalé","شعور بالإعياء","إحساس بالدوخة")),
    (r"\b(chute|tomb\w*|accident)\b|سقوط|حادث|طاح",("Chute ou accident signalé","سقوط أو حادث","طيحة أو حادث")),
    (r"\b(coupure|coup\w*|blessure|plaie)\b|جرح|تجرحت",("Blessure signalée","إصابة مبلغ عنها","جرح حسب الإفادة")),
]
REGIONS = [
    (r"\b(main|mains|doigt|doigts)\b|يدي|اليد|يدها|يده|صبع",("à la main","في اليد","فاليد")),
    (r"\b(bras|avant bras|coude)\b|ذراع|دراع",("au bras","في الذراع","فالدراع")),
    (r"\b(jambe|jambes|genou|cuisse)\b|ساق|ركبه|رجلي",("à la jambe","في الساق","فالرجل")),
    (r"\b(pied|pieds|cheville)\b|القدم|قدمي|كاحل",("au pied","في القدم","فالقدم")),
    (r"\b(tete|visage|front)\b|الراس|راسي|راسها|الوجه",("à la tête ou au visage","في الرأس أو الوجه","فالراس أو الوجه")),
]
LANG = {"fr":0,"ar":1,"darija":2}
# Les mentions hésitantes, multiples ou contradictoires ne donnent pas un titre trop précis.
UNCLEAR = re.compile(r"\b(peut etre|je crois|je pense|si|ou bien|mais|pas de|aucun|aucune)\b|ربما|يمكن|اظن")

def title_from_context(language, text="", scenario=None, confirmed=False, victim="inconnu"):
    i = LANG[language]
    n = " ".join(normalized(text).split())
    labels = rule_labels(text)
    if len(labels)>1 or UNCLEAR.search(n):
        # Ne pas transformer une explication hypothétique en diagnostic.
        if confirmed and scenario in BASE:
            return BASE[scenario][i]
        return {"fr":"Situation à préciser","ar":"حالة تحتاج إلى توضيح","darija":"حالة خاصها توضيح"}[language]
    if scenario in BASE and confirmed:
        topic = scenario
    elif len(labels)==1:
        topic = labels[0]
    else:
        topic = None
    if not confirmed and re.search(MORE[0][0],n):
        return MORE[0][1][i]
    if topic in ("brulure","hemorragie"):
        areas=[region[i] for pattern,region in REGIONS if re.search(pattern,n)]
        if len(areas)==1:
            prefix={"brulure":("Brûlure","حرق","حرق"),"hemorragie":("Saignement","نزيف","نزيف")}[topic][i]
            return prefix+" "+areas[0]
        if victim in ("enfant","nourrisson"):
            prefix={"brulure":("Brûlure","حرق","حرق"),"hemorragie":("Saignement","نزيف","نزيف")}[topic][i]
            ending={"enfant":("chez un enfant","لدى طفل","عند طفل"),"nourrisson":("chez un nourrisson","لدى رضيع","عند رضيع")}[victim][i]
            return prefix+" "+ending
    if topic == "arret_cardiaque" and (re.search(r"\b(arret cardiaque)\b|توقف القلب|القلب وقف",n) or confirmed):
        return ("Suspicion d’arrêt cardiaque","اشتباه في توقف القلب","اشتباه فتوقف القلب")[i]
    if topic in BASE:
        return BASE[topic][i]
    for pattern, options in MORE:
        if re.search(pattern,n):
            return options[i]
    if scenario in BASE:
        return {"fr":"Situation évoquée : ","ar":"حالة محتملة: ","darija":"حالة محتملة: "}[language]+BASE[scenario][i].lower()
    if urgent_intent(text):
        return ("Situation de détresse","حالة طارئة","حالة طارئة")[i]
    return FALLBACK[language]

def session_title(previous, state, user_text=""):
    # Le titre suit la situation et se précise au fil des informations déclarées.
    # Une réponse courte (« oui », « adulte »…) ne remplace pas un titre pertinent.
    text=state.circumstances or ""
    details=title_from_context(state.language,text,state.scenario,state.scenario_confirmed,state.victim)
    current=title_from_context(state.language,user_text,state.scenario,state.scenario_confirmed,state.victim)
    fallback=FALLBACK[state.language]
    changed=previous.subject!=state.subject or previous.scenario!=state.scenario
    if user_text and rule_labels(user_text) and len(rule_labels(user_text))==1 and (state.scenario is None or state.scenario in rule_labels(user_text)):
        # Les mots de la discussion les plus récents peuvent préciser le thème.
        return current if current!=fallback else details
    # Les circonstances sont la source privilégiée des précisions anatomiques.
    if user_text and state.scenario is None and any(re.search(pattern," ".join(normalized(user_text).split())) for pattern,_ in MORE) and current!=fallback:
        return current
    if details!=fallback:
        if not changed and previous.conversation_title and details in BASE.get(state.scenario,()):
            return previous.conversation_title
        return details
    if not changed and previous.conversation_title and previous.conversation_title!=fallback:
        return previous.conversation_title
    return current

def legacy_title(language, scenario, turns):
    # Les anciens enregistrements n'avaient pas de titre calculé ; on relit
    # uniquement les messages utilisateurs déjà anonymisés.
    for text in turns:
        if scenario and scenario not in rule_labels(text):
            continue
        title=title_from_context(language,text)
        if title!=FALLBACK[language]:
            return title
    if not scenario:
        for text in turns:
            title=title_from_context(language,text)
            if title!=FALLBACK[language]:
                return title
    return title_from_context(language,scenario=scenario)

def pdf_filename(title):
    # Seuls les titres générés ci-dessus sont passés ici. Les séparateurs
    # interdits sous Windows, caractères de contrôle et ponctuations sont retirés.
    safe=re.sub(r'[<>:"/\\|?*\x00-\x1f]'," ",title).strip(" .")
    return "MedAI - Bilan - "+" ".join(safe.split())[:100]+".pdf"
