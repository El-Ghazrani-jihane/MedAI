# MedAI — simulation pédagogique documentée

## Deux périmètres distincts

Le cahier des charges exige des fiches validées pour le guidage d'une
urgence. Une recommandation officielle établit la provenance médicale
de l'information mais ne valide pas, à elle seule, la transcription, les
conditions et les transitions de notre application. Le projet ne possède
pas encore de validation indépendante de ses fiches opérationnelles.

Le mode **Formation** (`/formation`) permet de présenter le principe
de la restitution séquentielle à partir de six cas **fictifs adultes**,
avec un contenu français fixe et des sources officielles. Ce n'est pas
le RAG clinique, un service de triage réel ni une certification.
Les protocoles signés du chat d'urgence et ses garde-fous restent inchangés.

## Sources consultées le 1er janvier 2027

| Cas | Source |
| --- | --- |
| Arrêt cardiaque | [ERC 2025 — Adult Basic Life Support, p. 3–5](https://www.erc.edu/media/wrhj5sye/gl2025-04-bls-e.pdf#page=4) |
| Étouffement | [ERC 2025 — First Aid, p. 17](https://www.erc.edu/media/i2vllpae/gl2025-12-faid-e.pdf#page=17), [Croix-Rouge française](https://www.croix-rouge.fr/les-gestes-de-premiers-secours/etouffement) |
| Hémorragie | [British Red Cross — Bleeding heavily](https://www.redcross.org.uk/first-aid/learn-first-aid/bleeding-heavily) |
| Brûlure thermique | [British Red Cross — Burns](https://www.redcross.org.uk/first-aid/learn-first-aid/burns?HighVisibilitySwitch=1), [NHS — Burns and scalds](https://www.nhs.uk/conditions/burns-and-scalds/), [NHS — First aid](https://www.nhs.uk/tests-and-treatments/first-aid/), [Queen Victoria Hospital — Burns first aid](https://www.qvh.nhs.uk/our-services/plastic-surgery-and-burns/burns/burns-first-aid-and-prevention/) |
| Inconscience avec respiration normale sans traumatisme | [ERC 2025 — First Aid, p. 15–16](https://www.erc.edu/media/i2vllpae/gl2025-12-faid-e.pdf#page=15) |
| Suspicion d'AVC | [British Red Cross — Stroke](https://www.redcross.org.uk/first-aid/learn-first-aid/stroke), [American Stroke Association](https://www.stroke.org/en/help-and-support/resource-library/lets-talk-about-stroke/stroke-tia-and-warning-signs) |

Les contenus sont des reformulations pédagogiques délimitées,
pas des transcriptions certifiées. Les numéros étrangers des sources
ne sont pas repris. Aucune prescription, posologie ou diagnostic.
Les liens sont ouverts à la demande de l'utilisateur ; aucun envoi
de données à ces sites depuis le mode formation.

## Intégration dans le chatbot

- `frontend/src/trainingCases.js` : catalogue fixe de cas fictifs, sources
  et étapes pédagogiques.
- `frontend/src/learningDialogue.js` : dialogue local déterministe, sélection
  uniquement par une demande d'apprentissage explicite, progression,
  répétition et arrêt sur texte non reconnu. Les messages d'urgence ne
  sélectionnent pas un exercice.
- `frontend/src/LearningChat.jsx` : conversation dans l'interface principale
  de MedAI, avec bulles de dialogue et sources à chaque réponse. Les
  messages restent en mémoire du navigateur ; ils ne créent pas de session
  de secours, de bilan, d'historique persistant, ni d'appel à Qdrant/LLM.
- `/formation` : ouvre le chat d'apprentissage au sein d'`App`. Les
  contrôles locaux habituels de compte et de santé de l'application
  peuvent continuer, mais ne reçoivent pas les messages d'apprentissage.
  La langue, le micro, le TTS et la collecte GPS du chat d'urgence ne
  s'appliquent pas à ce mode français.
- `npm test` : vérifications techniques des sources, de la progression
  et de la séparation du dialogue. Pas de validation clinique.

Dans PowerShell, avec Docker Desktop démarré :

```powershell
git pull origin agentAi
docker compose up -d --build frontend
```

Sur l'accueil http://127.0.0.1:5173/ (Ctrl+F5), saisir par exemple
`Je veux apprendre le massage cardiaque` ou cliquer sur **Information santé, médicaments et premiers secours (FR)**. Les commandes `suivant` et
`répéter` avancent ou répètent le parcours fictif. Les six exercices
restent également accessibles via http://127.0.0.1:5173/formation.

Le mode apprentissage doit être arrêté avant de commencer une session
d'urgence. Un texte non reconnu suspend le parcours et rappelle de
contacter les secours si la situation est réelle. Il ne génère aucune
consigne en réponse à l'interprétation de symptômes.

Lors de la soutenance, présenter ce mode comme une démonstration du
**principe** des réponses documentées séquentielles dans un dialogue, et
non comme un RAG clinique actif. L'approbation du projet académique ne
constitue pas une certification médicale ; la collection
`medai_protocols_v1` n'est pas modifiée.

Voir [SCENARIOS_MEDAI.md](SCENARIOS_MEDAI.md) pour les nouvelles fiches d’information santé (sans diagnostic ni prescription) et les parcours de secours différenciés.
