import unittest

from app.services.orientation import request_kind, orientation_text


class OrientationTests(unittest.TestCase):
    def test_explicit_questions(self):
        self.assertEqual(request_kind("Que dois-je faire en attendant les secours ?"), "advice")
        self.assertEqual(request_kind("Quel médicament dois-je prendre ?"), "medication")
        self.assertEqual(request_kind("شنو ندير؟"), "advice")
        self.assertEqual(request_kind("ما الدواء المناسب؟"), "medication")
        for message in ("Il ne respire plus, que dois-je faire ?", "J'ai pris un médicament", "oui", "non",
                        "Quel médicament donner ? Mon enfant ne respire plus", "démarrer le guidage"):
            self.assertIsNone(request_kind(message), message)

    def test_orientation_does_not_prescribe_or_offer_a_clinical_step(self):
        for language in ("fr", "ar", "darija"):
            advice = orientation_text(language)
            medicine = orientation_text(language, "medication")
            self.assertIn(advice, medicine)
            self.assertNotEqual(advice, medicine)
        self.assertIn("Appelez les secours", orientation_text("fr"))
        self.assertIn("ne peux pas en choisir un", orientation_text("fr", "medication"))


if __name__ == "__main__":
    unittest.main()
