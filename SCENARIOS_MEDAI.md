# MedAI — parcours différenciés et information santé

## Architecture et périmètre
- Le module TALN reconnaît les observations explicites avec les règles locales
  multilingues. Ollama n'est utilisé pour proposer une intention que si le
  contexte initial est indéterminé. Une réponse ambiguë à un scénario établi
  ne peut plus le transformer arbitrairement en un autre scénario.
- Le graphe propose une catégorie à confirmer, réutilise les observations
  textuelles explicites, et pose une question propre au scénario. La voix
  conserve la confirmation obligatoire des observations. Un changement de
  catégorie demande une nouvelle confirmation et efface les anciens faits.
- LangGraph, FastAPI, Qdrant, Redis, comptes, historique, Whisper et la
  génération du PDF restent en place. Le bilan inclut les observations
  spécifiques. Une fiche clinique signée et applicable reste obligatoire
  pour le guidage opérationnel. Aucun brouillon n'est approuvé automatiquement.
- L'orientation propose des informations à transmettre au régulateur,
  adaptées à la situation, et un lien documentaire public. Elle ne propose
  ni geste clinique non validé ni médicament personnalisé. Ne pas retarder
  l'appel aux secours pour utiliser ou lire le chatbot.
- Dans **Information santé**, des questions explicites sur le paracétamol,
  l'ibuprofène, les antibiotiques, les maux de tête et la fièvre adulte
  reçoivent des informations générales fixes sourcées (NHS/OMS). Les
  simulations fictives de premiers secours restent accessibles. Le mode
  pédagogique n'emploie pas le LLM ou Qdrant et ne crée pas de bilan patient.

## Exemples de test (situations fictives)
| Scénario | Message | Première information demandée après confirmation |
|---|---|---|
| Arrêt cardiaque | Mon père vient de s'effondrer devant moi et ne respire plus. Que dois-je faire ? | Réponse aux sollicitations : absence de respiration déjà déclarée |
| Étouffement | Mon frère s'étouffe en mangeant et n'arrive plus à parler. Comment puis-je l'aider ? | Toux : impossibilité de parler déjà déclarée |
| Hémorragie | Mon ami s'est profondément coupé le bras et saigne énormément. Que dois-je faire ? | Plaie visible : saignement déjà déclaré |
| Brûlure | Je me suis brûlée la main avec de l'eau bouillante. Comment dois-je réagir ? | Cloques : cause thermique déclarée |
| Inconscience | Une personne vient de s'évanouir devant moi, mais elle respire normalement. Que dois-je faire ? | Respiration normale (reconfirmation en raison de la phrase composée) |
| AVC | Ma mère a soudainement le visage affaissé d'un côté et des difficultés à parler. Que dois-je faire ? | Faiblesse d'un bras : visage et parole déjà déclarés |

Les réponses aux questions et la classification ne sont pas des diagnostics.
Un test vérifie notamment qu'un modèle simulé proposant toujours « hémorragie »
n'est pas interrogé pour les six exemples ni pour les réponses d'un cas connu.

## Vérifications locales
Avec Docker Desktop démarré (PowerShell, racine MedAI) :
```powershell
git pull origin agentAi
docker compose up -d --build api frontend
powershell -ExecutionPolicy Bypass -File .\scripts\test-scenarios.ps1
```
Ce script ouvre six sessions invitées fictives, vérifie l'intention, la première
question spécifique et le bilan, puis supprime les sessions. Il ne télécharge
aucun modèle ni ne réindexe Qdrant. Pour tester les gestes documentaires hors
urgence, saisir `Simulation étouffement` depuis l'accueil ou `À quoi sert le
paracétamol ?` pour l'information générale sur un médicament.

Les tests unitaires couvrent les six parcours, la stabilité d'un scénario,
la confirmation vocale, les demandes de médicaments, la séparation des
observations et les langues. Le scénario technique n'est pas une validation
clinique ni un test de performance sur données réelles.
