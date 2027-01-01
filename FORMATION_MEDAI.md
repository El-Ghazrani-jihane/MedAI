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

## Implémentation et démonstration

- `frontend/src/trainingCases.js` : catalogue fixe de cas fictifs,
  périmètres, questions, réponses, références et progression déterministe.
- `frontend/src/Training.jsx` : interface locale autonome, sans appel
  au backend, à Qdrant, au LLM, au micro ou à la géolocalisation.
- `/formation` : route évaluée avant de monter `App`, donc sans session
  de secours, authentification ou historique. Le lien figure sur l'accueil.
- `npm test` : vérification technique du catalogue et de la progression.
  Cela ne démontre ni l'efficacité médicale ni la validation clinique.

Dans PowerShell, avec Docker Desktop démarré :

```powershell
git pull origin agentAi
docker compose up -d --build frontend
```

Ouvrir http://127.0.0.1:5173/formation et faire Ctrl+F5.
Aucune réindexation des PDF ni téléchargement de modèle n'est nécessaire
pour ces modifications du frontend (la construction peut réutiliser les
couches Docker précédentes).

Lors de la soutenance, présenter le mode formation comme une démonstration
du **principe** de guidage documentaire séquentiel, et non comme un RAG
clinique actif. Pour ce dernier, la collection `medai_protocols_v1` doit
être alimentée par des fiches véritablement validées et signées.
