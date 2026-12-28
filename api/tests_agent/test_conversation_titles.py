import unittest
from app.services.conversation_titles import title_from_context, pdf_filename
class TitleTests(unittest.TestCase):
    def test_specific_french_arabic_and_darija_titles(self):
        for lang,text,expected in [
            ("fr","Je me suis brûlée la main","Brûlure à la main"),
            ("fr","Il saigne du bras","Saignement au bras"),
            ("fr","J'ai mal au ventre","Douleur abdominale signalée"),
            ("fr","Je ne respire pas normalement","Difficultés respiratoires"),
            ("ar","حروق في يدي","حرق في اليد"),
            ("darija","كيخرج ليا الدم فالدراع","نزيف فالدراع"),
        ]:
            with self.subTest(text=text): self.assertEqual(title_from_context(lang,text),expected)
    def test_names_are_not_copied_and_ambiguous_remains_generic(self):
        text="Mon frère Jean Dupont saigne du bras, son téléphone est 0600000000"
        name=pdf_filename(title_from_context("fr",text))
        self.assertEqual(name,"MedAI - Bilan - Saignement au bras.pdf")
        self.assertEqual(title_from_context("fr","Peut-être un AVC"),"Situation à préciser")
