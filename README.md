# MedAI — Assistant intelligent de premiers secours

**Projet académique — ENSA Tanger (GINF3), 2026–2027**

## Équipe du projet
- Jihane El Ghazrani
- Tasnim Chaoui

## Description
Développement d'un chatbot agentique de TALN dédié aux premiers secours et à l'assistance pré-hospitalière.

Le système repose sur une architecture déterministe et sécurisée (Guardrails), où le LLM assure uniquement la compréhension du langage naturel, tandis que les consignes médicales proviennent exclusivement d'une base de protocoles validés (Croix-Rouge, Croissant-Rouge, ERC), sans génération médicale libre.

## Fonctionnalités
- Détection et classification des situations d'urgence.
- Assistance guidée étape par étape selon des protocoles validés.
- Interface vocale et multilingue (Français, Arabe, Darija).
- Géolocalisation pour faciliter l'intervention des secours.
- Génération d'un bilan secouriste pour la transmission aux équipes médicales.
- Conversation texte/voix sans inscription ; compte facultatif et historique privé facultatif.

## Stack technique
- **Backend :** Python, FastAPI, LangGraph.
- **IA / NLP :** LLM, RAG, Whisper, Ollama.
- **Vector Database :** Qdrant.
- **Sécurité :** Guardrails, Pydantic, Presidio.
- **Déploiement :** Docker, Docker Compose, Caddy.

## Sprint 2 — Qdrant
Voir [QDRANT_SPRINT2.md](QDRANT_SPRINT2.md) pour la procédure locale d’ingestion et de recherche hybride.

## MedAI 3.4 — auto-secours, témoin, bilans PDF consultables et titres contextuels

Voir [MEDAI_BILAN.md](MEDAI_BILAN.md) pour les parcours, l'export PDF et la mise à jour ciblée sur la branche `agentAi`.

## MedAI 2.2 — accès compte et latence

Voir [CHAT_RAPIDE.md](CHAT_RAPIDE.md) pour la mise à jour ciblée sans réindexation, les accès visibles et les réglages du moteur local.

## Agent LangGraph — prototype académique

Voir [AGENT_MEDAI.md](AGENT_MEDAI.md) pour les commandes de démarrage, l'architecture, les tests, l'intégration Qdrant/Ollama, le mode dégradé et la procédure de revue par expert. **Le projet ne contient aucune fiche clinique approuvée et n'est pas destiné à un usage réel en situation d'urgence.**

## Mise en service locale complète (Windows)

Après mise à jour de la branche `feature/qdrant`, depuis la racine du projet
(avec Docker Desktop démarré et le fichier `.env` local existant) :

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\setup-medai.ps1
```

Le script initialise et enrichit Qdrant sans recalculer les vecteurs existants,
installe les modèles locaux Qwen2.5 3B et Whisper small, reconstruit les services,
vérifie/remplace la source IFRC si nécessaire, indexe uniquement les nouveaux
blocs, prépare les dossiers de revue et exécute les tests. Le téléchargement et
la vectorisation du nouveau PDF IFRC peuvent prendre longtemps sur CPU. Le
script est relançable et ne supprime aucun volume. Il modifie uniquement les
quatre paramètres locaux `OLLAMA_MODEL`, `OLLAMA_TIMEOUT_SECONDS`,
`WITH_ASR` et `ASR_ENABLED` dans le fichier `.env`.
Pour une mise à jour rapide de l'interface et du catalogue sans téléchargement :

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\setup-medai.ps1 -SkipIFRC -SkipModels
```

- Chat : http://localhost:5173
- Santé technique : http://localhost:5173/v1/health
- Qdrant : http://localhost:6333/dashboard
- Audit documentaire : `data/knowledge/audit.json`

Voir [CHAT_COMPTES.md](CHAT_COMPTES.md) pour la mise à jour rapide et les comptes.

En mode invité, le dialogue conserve les bulles dans la mémoire de l'onglet jusqu'à fermeture
de la session ou rechargement de la page. Les réponses structurées du bilan
sont conservées temporairement dans Redis (TTL 30 min). En français, arabe et
darija, le classifieur propose une situation, l'utilisateur la confirme, puis
le graphe recueille les observations déclarées quand aucune fiche applicable
n'est active. Il n'utilise jamais le modèle pour produire des gestes médicaux.
La synthèse de fin est déterministe. Les anciens gestes, lorsqu'une fiche
signée existe, sont repliés dans l'historique et ne sont pas des consignes
actuelles. Avec un compte, les échanges non cliniques des nouvelles sessions sont archivés dans PostgreSQL par défaut ; l’utilisateur peut désactiver l’historique dans Confidentialité avant de démarrer une session. Aucune certification clinique n'est fournie par l'installation.


### Vérifier rapidement les accès depuis Windows

Après avoir récupéré cette version, pour reconstruire l'interface et l'API
sans télécharger de modèles ni réindexer les documents :

```powershell
docker compose up -d --build api frontend proxy
docker compose ps
Invoke-RestMethod http://127.0.0.1:8000/health
Invoke-RestMethod http://127.0.0.1:6333/collections
Invoke-RestMethod http://127.0.0.1:5173/v1/health
```

Le proxy expose 8000 (FastAPI) et 6333 (Qdrant) sur la boucle locale
Windows uniquement. API et Qdrant demeurent sur des réseaux Docker internes.
Ouvrir les URL dans le navigateur du poste exécutant Docker, de préférence
avec l'adresse IPv4 `127.0.0.1`. Les volumes nommés sont conservés.
Ne pas utiliser `docker compose down -v` pour dépanner les accès.


La mise en service utilise des modules Python intégrés aux images pour les
sondes Qdrant, BGE-M3 et Whisper. Elle n'envoie plus de code Python (ou de
guillemets imbriqués) au Docker CLI via PowerShell, y compris sous Windows
PowerShell 5.1. Elle attend explicitement les services locaux avant le test
conversationnel. Avec `-SkipIFRC`, seuls les modèles et le corpus déjà
indexé sont préparés ; les téléchargements et builds de modèles peuvent
être repris en relançant la même commande.


### Reprise après un conflit Windows sur le port 5432

PostgreSQL n'est plus publié sur l'hôte Windows : l'API utilise
`postgres:5432` sur `medai_network` et attend que sa base soit prête.
Une autre installation PostgreSQL sur le PC peut donc rester en service.
Le volume `postgres_data` et tous les volumes Qdrant/modèles sont conservés.

Si les téléchargements Qwen et Whisper sont déjà terminés et que le
démarrage s'est arrêté sur un conflit de publication du port 5432, il
suffit de mettre à jour le dépôt puis de reprendre avec les images déjà construites, sans retéléchargement :

```powershell
docker compose --profile llm up -d --no-build --pull never
powershell -ExecutionPolicy Bypass -File .\scripts\verify-medai.ps1 -AvecModeles
```

La vérification inclut désormais la connexion PostgreSQL réelle via
`http://127.0.0.1:8000/health/postgres`. Ne pas supprimer les volumes ni
arrêter les autres installations PostgreSQL de Windows.


### Reprise après une incompatibilité PyAV / Faster-Whisper

Faster-Whisper 1.2.1 utilise l'ancien argument `metadata_errors` de PyAV.
La version 19 de PyAV l'a supprimé. L'image API épingle désormais
Faster-Whisper 1.2.1 et PyAV 18.0.0 ; le build vérifie le décodage réel d'un
WAV synthétique avant tout chargement du modèle.

Si les poids Qwen/Whisper sont déjà présents, reconstruire uniquement l'API :

```powershell
docker compose build api
docker compose --profile llm up -d --no-build --pull never api
powershell -ExecutionPolicy Bypass -File .\scripts\verify-medai.ps1 -AvecModeles
```

Les poids et les points Qdrant restent dans les volumes existants.
Le test audio synthétique ne valide pas la précision de transcription.


### Correction de la pagination IFRC

L'édition officielle de 594 pages a été téléchargée et contrôlée : la page
physique 158 termine le chapitre sur l'inconscience, et le chapitre
adolescent/adulte sur l'arrêt cardiaque commence à la page 159, malgré le
sommaire. Le catalogue `s2-review-3` corrige les plages et vérifie
l'empreinte SHA-256 de l'édition exacte. Les contrôles de décodage et de
pagination restent actifs. Relancer le script avec `-SkipModels` pour
récupérer et indexer le PDF, sans recalculer les embeddings déjà compatibles.

Extraction vérifiée localement sur ce fichier avec PyMuPDF 1.26.6 :
594 pages, 1 326 blocs documentaires, zéro erreur de lecture. Le total
attendu avec les 472 blocs existants est de 1 798 points après indexation.

## MedAI v3 — branche agentAi

Le parcours d'inscription, la conversation texte/voix avec confirmation, la
synthèse vocale locale et la nouvelle interface sont documentés dans
[AGENTAI_AUDIT.md](AGENTAI_AUDIT.md). Après avoir basculé sur `agentAi`,
lancer `powershell -ExecutionPolicy Bypass -File .\scripts\update-medai-chat.ps1`.
Conserver les volumes, les modèles téléchargés et les PDF. Le prototype
reste non certifié ; la collection documentaire n'autorise pas le guidage
médical sans fiches signées.

### MedAI v3.1 — correction du dialogue et de l'expérience

Voir [GUIDAGE_A_VALIDER.md](GUIDAGE_A_VALIDER.md). La voie de détresse
fonctionne sans modèle ; la sidebar permet aussi la déconnexion pendant
une session sans interrompre le recueil. L'historique est automatique
pour les comptes par défaut, avec réglage global de confidentialité.


### MedAI v3.2 — parcours compte, interface et voix

- Parcours de connexion et d’inscription indépendants, accès invité sans barre latérale.
- Historique privé dans la navigation latérale des comptes ; une archive s’ouvre en lecture seule dans l’espace principal.
- Déconnexion uniquement dans la navigation, avec retour à l’espace invité.
- Mode **Texte** par défaut ou **Voix** en lecture automatique, indépendamment du microphone. Une voix installée localement est préférée ; aucun service distant n’est sélectionné. Les enregistrements des étapes cliniques restent soumis à leur signature.
- Mise à jour sans réindexation : depuis la branche `agentAi`, exécuter `scripts/update-medai-chat.ps1`. Ouvrir `http://127.0.0.1:5173/`.

La version 3.2 ne modifie ni les fiches médicales ni la collection documentaire. Le guidage est conditionné par les fiches approuvées ; voir [GUIDAGE_A_VALIDER.md](GUIDAGE_A_VALIDER.md).

### Mode formation (démonstration académique)

Le chat d’apprentissage intégré à MedAI (`/formation`) propose six
exercices fictifs adultes, avec réponses pédagogiques fixes et liens sources (ERC 2025,
Croix-Rouge, NHS, American Stroke Association). Depuis l’accueil, une
demande explicite comme « Je veux apprendre le massage cardiaque »
ouvre ce mode. Il est distinct du chat d’urgence : sans LLM, sans
données de patients, sans publication de protocole ni activation d’un
RAG clinique. Voir [FORMATION_MEDAI.md](FORMATION_MEDAI.md).

Parcours différenciés, tests de dialogue et information santé : voir [SCENARIOS_MEDAI.md](SCENARIOS_MEDAI.md).
