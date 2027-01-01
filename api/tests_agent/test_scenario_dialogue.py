"""Regression suite: six real utterances, deterministic node transitions.
Runs without a model, network, Redis or Qdrant; also tests compiled LangGraph
when installed (e.g. inside Docker). All scenarios are fictional.
"""
import unittest
from unittest.mock import Mock
import importlib.util

from app.agent.graph import build_nodes, build_graph
from app.schemas.agent import SessionState, Turn
from app.services.bilan_service import bilan
from app.services.classifier import local_classification

CASES = (
    ("Mon père vient de s’effondrer devant moi et ne respire plus. Que dois-je faire ?", "arret_cardiaque", "consciousness", "respiration normale"),
    ("Mon frère s’étouffe en mangeant et n’arrive plus à parler. Comment puis-je l’aider ?", "etouffement", "can_cough", "tousser"),
    ("Mon ami s’est profondément coupé le bras et saigne énormément. Que dois-je faire ?", "hemorragie", "visible_wound", "plaie"),
    ("Je me suis brûlée la main avec de l’eau bouillante. Comment dois-je réagir ?", "brulure", "burn_blisters", "cloques"),
    ("Une personne vient de s’évanouir devant moi, mais elle respire normalement. Que dois-je faire ?", "inconscience", "breathing_normal", "chute"),
    ("Ma mère a soudainement le visage affaissé d’un côté et des difficultés à parler. Que dois-je faire ?", "avc", "arm_weakness", "heure"),
)


class ScenarioDialogueTests(unittest.TestCase):
    def setUp(self):
        # An intentionally unreliable fallback cannot influence clear inputs
        # or answers to a known case.
        self.classifier = Mock()
        self.classifier.classify.return_value = ("hemorragie", "mock")
        self.classifier.classify_interactive.return_value = ("hemorragie", "mock")
        self.registry = Mock()
        self.registry.find.return_value = None
        self.nodes = build_nodes(self.classifier, self.registry)

    def start(self, language="fr"):
        self.s = SessionState(id="test", created_at="2027-01-01T00:00:00+00:00", language=language)

    def turn(self, text, source="text", kind="text"):
        state = {"session": self.s, "turn": Turn(kind=kind, value=text, revision=self.s.revision, input_source=source)}
        state.update(self.nodes["route"](state))
        if state["route"] in ("resolve", "classify"):
            state.update(self.nodes[state["route"]](state))
        state.update(self.nodes["render"](state))
        self.s = state["session"]
        return state["response"]

    def finish_questions(self, response):
        for _ in range(8):
            q = response["observation_question"]
            if not q:
                break
            response = self.turn("adulte" if q == "victim" else "oui")
            self.assertIsNone(response["protocol"])
        self.assertIsNone(response["observation_question"])
        return response

    def test_six_exact_user_prompts_and_distinct_followups(self):
        for text, case, field, advice in CASES:
            with self.subTest(case=case):
                self.start()
                self.assertEqual(local_classification(text), (case, "rule"))
                r = self.turn(text)
                self.assertEqual(r["scenario"], case)
                self.assertFalse(r["scenario_confirmed"])
                self.assertIn(advice, r["message"])
                self.assertTrue(r["case_reference"]["url"].startswith("https://"))
                self.assertIsNone(r["protocol"])
                r = self.turn("oui")
                self.assertTrue(r["scenario_confirmed"])
                self.assertEqual(r["observation_question"], field)
                r = self.finish_questions(r)
                self.assertEqual(r["scenario"], case)
                self.assertIn(advice, r["message"])
                b = bilan(self.s)
                self.assertEqual(b["scenario_reported"], case)
                self.assertEqual(b["confirmed_steps"], [])
        self.classifier.classify_interactive.assert_not_called()

    def test_choking_followup_does_not_become_hemorrhage(self):
        self.start()
        self.turn(CASES[1][0])
        self.assertEqual(self.s.case_observations["can_speak"], "non")
        r = self.turn("oui")
        self.assertEqual(r["observation_question"], "can_cough")
        r = self.turn("Je suis paniquée")
        self.assertEqual(r["scenario"], "etouffement")
        self.assertTrue(r["scenario_confirmed"])
        r = self.turn("Il ne peut plus tousser")
        self.assertEqual(self.s.case_observations["can_cough"], "non")
        self.assertEqual(r["scenario"], "etouffement")
        r = self.turn("Il ne respire plus")
        self.assertEqual(r["observations"]["breathing_normal"], "non")
        self.assertEqual(r["scenario"], "etouffement")
        self.classifier.classify_interactive.assert_not_called()

    def test_false_bleeding_cues_do_not_trigger_hemorrhage(self):
        self.assertEqual(local_classification("Il s'étouffe avec un steak saignant"), ("etouffement", "rule"))
        self.assertIsNone(local_classification("Il ne saigne pas"))
        self.start()
        self.turn(CASES[1][0])
        self.turn("oui")
        r = self.turn("Il ne saigne pas")
        self.assertEqual(r["scenario"], "etouffement")
        self.assertTrue(r["scenario_confirmed"])

    def test_medication_question_is_not_an_observation_or_classification(self):
        self.start()
        self.turn(CASES[1][0])
        before = self.turn("oui")
        r = self.turn("Quel médicament lui donner ?")
        self.assertEqual(r["scenario"], "etouffement")
        self.assertEqual(r["observation_question"], before["observation_question"])
        self.assertIn("ne peux pas en choisir", r["message"])
        self.assertIsNone(r["protocol"])
        self.classifier.classify_interactive.assert_not_called()

    def test_voice_requires_confirmation_and_preserves_case(self):
        self.start()
        self.turn("Il s'étouffe", source="voice")
        self.turn("oui", source="voice")
        self.turn("une autre personne", source="voice")
        r = self.turn("oui", source="voice")
        self.assertEqual(r["observation_question"], "can_speak")
        r = self.turn("non", source="voice")
        self.assertTrue(r["voice_confirmation"])
        self.assertNotIn("can_speak", self.s.case_observations)
        r = self.turn("oui", source="voice")
        self.assertEqual(self.s.case_observations["can_speak"], "non")
        self.assertEqual(r["observation_question"], "can_cough")

    def test_switch_requires_confirmation_and_resets_old_facts(self):
        self.start()
        self.turn(CASES[1][0])
        self.turn("oui")
        r = self.turn("La personne saigne beaucoup")
        self.assertEqual(r["scenario"], "hemorragie")
        self.assertFalse(r["scenario_confirmed"])
        self.assertNotIn("can_speak", self.s.case_observations)
        self.assertIsNone(r["protocol"])

    def test_case_catalog_is_multilingual(self):
        for language, text, label in [("ar", "هذا الشخص يعاني من اختناق", "اختناق"),
                                       ("darija", "هاد الشخص كيشرق", "شرق")]:
            self.start(language)
            r = self.turn(text)
            self.assertEqual(r["scenario"], "etouffement")
            self.assertIn(label, r["message"])
            r = self.turn("نعم" if language == "ar" else "آه")
            self.assertEqual(r["observation_question"], "can_speak")

    @unittest.skipUnless(importlib.util.find_spec("langgraph"), "LangGraph absent de cet environnement")
    def test_compiled_langgraph_exact_choking_case(self):
        self.start()
        graph = build_graph(self.classifier, self.registry)
        result = graph.invoke({"session": self.s, "turn": Turn(kind="text", value=CASES[1][0], revision=0)})
        self.assertEqual(result["response"]["scenario"], "etouffement")
        result = graph.invoke({"session": result["session"], "turn": Turn(kind="text", value="oui", revision=1)})
        self.assertEqual(result["response"]["observation_question"], "can_cough")
        self.assertIsNone(result["response"]["protocol"])


if __name__ == "__main__":
    unittest.main()
