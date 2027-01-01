"""Bilan de transmission : PDF local, sans diagnostic ni contenu généré."""
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from threading import Lock
import re

import arabic_reshaper
from bidi.algorithm import get_display
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

from app.services.classifier import SCENARIOS
from app.templates.messages import LABELS, SUBJECT_LABELS, OBS_LABELS

FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")
FONT_LOCK = Lock()
LOGO = Path(__file__).resolve().parents[1] / "templates" / "medai-logo.png"
INK = colors.HexColor("#17363c")
TEAL = colors.HexColor("#115c57")
MUTED = colors.HexColor("#547278")
LINE = colors.HexColor("#d9e6e3")
PALE = colors.HexColor("#f0f6f4")
AMBER = colors.HexColor("#fff5e7")

FR = {
    "title":"Bilan de transmission préhospitalière",
    "subtitle":"Rapport déclaratif • Prototype académique",
    "purpose":"À lire au régulateur ou à remettre à l'équipe de secours. N'attendez pas ce document pour appeler les secours.",
    "situ":"Situation déclarée (non diagnostiquée)", "person":"Personne concernée",
    "observations":"Observations déclarées", "victim":"Groupe d’âge",
    "conscious":"Réponse aux sollicitations", "breathing":"Respiration déclarée normale",
    "location":"Localisation déclarée (à vérifier)", "landmark":"Adresse ou repère de l’urgence", "gps":"GPS de l’appareil (pas nécessairement celui de la victime)", "accuracy":"Précision GPS (m)",
    "circumstances":"Circonstances / description",
    "call":"Appel aux secours", "call_yes":"Appel déclaré par l'utilisateur",
    "call_no":"Aucun appel déclaré (ne signifie pas qu'aucun appel n'a été passé)",
    "start":"Début de session (UTC)", "generated":"Édité le (UTC)", "unknown":"Non renseigné",
    "not_assessed":"Non évaluée", "steps":"Étapes de fiche confirmées dans le dialogue",
    "steps_note":"Une confirmation dans le dialogue ne constitue pas une preuve de réalisation.",
    "no_steps":"Aucune étape de fiche validée confirmée.",
    "privacy":"Données sensibles : partager uniquement avec les secours. Ce document ne remplace ni une évaluation médicale ni un dossier médical.",
    "page":"Page", "continued":"Bilan de transmission — suite",
}
AR = {
    "title":"ملخص تسليم الحالة قبل المستشفى",
    "subtitle":"تقرير بالمعلومات المبلغ عنها • نموذج أكاديمي",
    "purpose":"اقرأ المعلومات للمجيب أو سلمها لفريق الإسعاف. لا تنتظر هذا المستند للاتصال بالطوارئ.",
    "situ":"الحالة المبلغ عنها (ليست تشخيصا)", "person":"الشخص المعني",
    "observations":"الملاحظات المبلغ عنها", "victim":"الفئة العمرية",
    "conscious":"الاستجابة للنداء", "breathing":"التنفس الطبيعي حسب الإفادة",
    "location":"الموقع المبلغ عنه (يجب التحقق منه)", "landmark":"عنوان أو علامة مكان الطوارئ", "gps":"موقع الجهاز (ليس بالضرورة موقع المصاب)", "accuracy":"دقة الموقع (م)",
    "circumstances":"الظروف والوصف",
    "call":"الاتصال بالطوارئ", "call_yes":"أبلغ المستخدم عن الاتصال",
    "call_no":"لم يتم الإبلاغ عن اتصال (لا يعني أنه لم يتم الاتصال)",
    "start":"بداية الجلسة (UTC)", "generated":"وقت إصدار التقرير (UTC)", "unknown":"غير مذكور",
    "not_assessed":"غير مقيّمة", "steps":"خطوات البطاقة المؤكدة في الحوار",
    "steps_note":"التأكيد في الحوار ليس دليلا على تنفيذ الخطوة.",
    "no_steps":"لا توجد خطوة معتمدة مؤكدة.",
    "privacy":"معلومات حساسة: شاركها مع فريق الإسعاف فقط. هذه الوثيقة لا تعوض التقييم الطبي أو السجل الطبي.",
    "page":"صفحة", "continued":"ملخص تسليم الحالة — تابع",
}
# La darija utilise le même format de transmission en arabe standard,
# avec le vocabulaire déclaré de la session.
def clean(text):
    return re.sub(r"[\x00-\x08\x0b-\x1f\x7f\u202a-\u202e\u2066-\u2069]", "", str(text or ""))

def date_label(value):
    if not value:
        return ""
    try:
        return datetime.fromisoformat(value).astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    except (ValueError, TypeError):
        return ""

def register_fonts():
    with FONT_LOCK:
        if "MedAI-Regular" not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont("MedAI-Regular", str(FONT_DIR/"DejaVuSans.ttf")))
            pdfmetrics.registerFont(TTFont("MedAI-Bold", str(FONT_DIR/"DejaVuSans-Bold.ttf")))


def render_bilan(report, language):
    register_fonts()
    l = FR if language == "fr" else AR
    rtl = language != "fr"
    out = BytesIO()
    c = canvas.Canvas(out, pagesize=A4, pageCompression=1)
    c.setTitle("MedAI - Bilan de transmission")
    c.setAuthor("MedAI")
    width, height = A4
    margin = 43
    content_width = width-2*margin
    y, page = 0, 0
    def visual(text):
        text = clean(text)
        if rtl or re.search(r"[\u0600-\u06ff]", text):
            return get_display(arabic_reshaper.reshape(text), base_dir="R" if rtl else "L")
        return text
    def measure(text, font, size):
        return pdfmetrics.stringWidth(visual(text),font,size)
    def lines(text, font, size, span):
        # Long words/URLs must not run off the page; wrap before shaping.
        output=[]
        for paragraph in clean(text).split("\n"):
            current=""
            for word in paragraph.split():
                if current and measure(current+" "+word,font,size)>span:
                    output.append(current);current=""
                while measure(word,font,size)>span:
                    end=1
                    while end<len(word) and measure(word[:end+1],font,size)<=span:
                        end+=1
                    output.append(word[:end]);word=word[end:]
                current=(current+" "+word).strip()
            output.append(current)
        return output or [""]
    def text_at(text,x,baseline,span,size=10,font="MedAI-Regular",colour=INK,force_ltr=False):
        c.setFillColor(colour);c.setFont(font,size)
        if rtl and not force_ltr:
            c.drawRightString(x+span,baseline,visual(text))
        else:
            c.drawString(x,baseline,visual(text) if not force_ltr else clean(text))
    def footer():
        c.setStrokeColor(LINE);c.line(margin,63,width-margin,63)
        for i,line in enumerate(lines(l["privacy"],"MedAI-Regular",8,content_width-55)):
            text_at(line,margin,48-i*10,content_width-55,8,colour=MUTED)
        c.setFont("MedAI-Regular",8);c.setFillColor(MUTED);c.drawRightString(width-margin,23,f"{page}")
    def new_page():
        nonlocal y,page
        if page:
            footer();c.showPage()
        page+=1
        c.setFillColor(TEAL);c.rect(0,height-9,width,9,fill=1,stroke=0)
        c.drawImage(str(LOGO),margin,height-67,33,33,mask="auto")
        c.setFillColor(INK);c.setFont("MedAI-Bold",19);c.drawString(margin+44,height-57,"MedAI")
        text_at(l["subtitle"],width-240,height-55,197,9,colour=MUTED)
        c.setStrokeColor(LINE);c.line(margin,height-84,width-margin,height-84)
        title=l["title"] if page==1 else l["continued"]
        text_at(title,margin,height-113,content_width,18,"MedAI-Bold")
        y=height-130
    def ensure(n):
        if y-n<86:new_page()
    def paragraph(text,size=10,colour=INK,bold=False):
        nonlocal y
        font="MedAI-Bold" if bold else "MedAI-Regular"
        for line in lines(text,font,size,content_width):
            ensure(size+5);text_at(line,margin,y,content_width,size,font,colour);y-=size+5
        y-=5
    def heading(title):
        nonlocal y
        ensure(42)
        c.setFillColor(PALE);c.roundRect(margin,y-23,content_width,24,5,stroke=0,fill=1)
        text_at(title,margin+10,y-14,content_width-20,10,"MedAI-Bold",TEAL)
        y-=36
    def field(label,value,force_ltr=False):
        nonlocal y
        value=clean(value) or l["unknown"]
        ensure(38)
        text_at(label,margin,y,content_width,9,"MedAI-Bold",MUTED);y-=15
        if force_ltr:
            text_at(value,margin,y,content_width,11,force_ltr=True)
            y-=21
        else:
            paragraph(value,11)
    def pair(left,right):
        nonlocal y
        gap=14;span=(content_width-gap)/2
        groups=[]
        for label,value in (left,right):
            groups.append((label,lines(clean(value) or l["unknown"],"MedAI-Regular",11,span-20)))
        h=max(len(x[1]) for x in groups)*15+36
        ensure(h+7)
        for i,(label,value_lines) in enumerate(groups):
            x=margin+(1-i if rtl else i)*(span+gap)
            c.setFillColor(PALE);c.roundRect(x,y-h,span,h,6,stroke=0,fill=1)
            text_at(label,x+10,y-15,span-20,8,"MedAI-Bold",MUTED)
            for j,line in enumerate(value_lines):
                text_at(line,x+10,y-32-j*15,span-20,11,force_ltr=label in (l["start"], l["generated"]))
        y-=h+12

    new_page()
    paragraph(l["purpose"],10,TEAL)
    pair((l["start"],date_label(report["started_at"])),(l["generated"],date_label(report["generated_at"])))
    scenario=report.get("scenario_reported")
    subject=report.get("subject","unknown")
    scenario_label=LABELS[language][SCENARIOS.index(scenario)] if scenario in SCENARIOS else l["unknown"]
    subject_label=SUBJECT_LABELS[language].get(subject,l["unknown"]) if subject!="unknown" else l["unknown"]
    pair((l["person"],subject_label),(l["situ"],scenario_label))
    heading(l["call"])
    call=l["call_yes"] if report.get("call_confirmed") else l["call_no"]
    paragraph(call,10)
    if report.get("called_at"):
        text_at(date_label(report.get("called_at"))+" UTC",margin,y,content_width,9,colour=MUTED,force_ltr=True)
        y-=16
    heading(l["observations"])
    fmt=lambda value: OBS_LABELS[language].get(value,l["unknown"]) if value not in (None,"inconnu") else l["unknown"]
    pair((l["victim"],fmt(report.get("victim"))),(l["breathing"],fmt(report.get("breathing_normal_reported"))))
    field(l["conscious"],fmt(report.get("consciousness_reported")) if subject=="other" else l["not_assessed"])
    for item in report.get("case_observations", []):
        # The label is supplied by the deterministic scenario catalog.
        paragraph(str(item.get("question", "")) + " " + fmt(item.get("answer")), 10)
    heading(l["circumstances"])
    paragraph(report.get("circumstances_reported") or l["unknown"],10)
    heading(l["location"])
    loc=report.get("location_reported") or {}
    gps=l["unknown"]
    if loc.get("latitude") is not None and loc.get("longitude") is not None:
        gps=f"{loc['latitude']:.5f}, {loc['longitude']:.5f}"
    field(l["gps"],gps,force_ltr=loc.get("latitude") is not None and loc.get("longitude") is not None)
    if loc.get("accuracy_m") is not None:
        field(l["accuracy"],f"{loc['accuracy_m']:.0f}",force_ltr=True)
    field(l["landmark"],loc.get("landmark"))
    steps=report.get("confirmed_steps",[])
    if steps:
        heading(l["steps"]);paragraph(l["steps_note"],9,MUTED)
        for step in steps:
            paragraph(f"{step.get('fiche_id','')} / {step.get('version','')} / {step.get('step_id','')} · {date_label(step.get('at'))} UTC",9)
    else:
        paragraph(l["no_steps"],9,MUTED)
    footer();c.save()
    return out.getvalue()
