# MedAI — Assistant intelligent de premiers secours

**Projet académique | ENSA Tanger · GINF3 · 2026–2027**

**Équipe : Jihane El Ghazrani et Tasnim Chaoui**

## Présentation du projet

MedAI est un chatbot multilingue d'aide aux premiers secours et à l'assistance pré-hospitalière. Il permet à une personne en difficulté ou à un témoin de décrire une situation, de répondre à des questions adaptées et de préparer un bilan à transmettre aux secours.

**Principe :** l'IA comprend, le système vérifie et seul un protocole validé peut déterminer les gestes à effectuer.

Le projet est un prototype académique. Il ne pose pas de diagnostic, ne prescrit pas de médicaments et ne remplace pas les secours. Le mécanisme de guidage médical est prévu, mais reste verrouillé tant qu'aucune fiche applicable n'a été approuvée.

## Fonctionnalités de la version finale

- Chat en français, arabe standard et darija, par texte ou par voix.
- Classification de six situations d'urgence possibles : arrêt cardiaque, étouffement, hémorragie, brûlure, perte de conscience et AVC.
- Accès aux numéros d'urgence et dialogue adapté au scénario, pour soi-même ou pour un témoin.
- Géolocalisation avec l'autorisation de l'utilisateur, précision estimée et saisie d'un repère en secours. Carte OpenStreetMap facultative, affichée uniquement après accord de l'utilisateur.
- Génération, téléchargement et consultation du bilan PDF.
- Mode invité ou compte personnel avec historique privé des conversations et des bilans.
- Transcription vocale locale et choix entre réponse écrite ou vocale.
- Simulations pédagogiques de premiers secours et informations générales de santé sourcées, distinctes du chat d'urgence.

## Architecture et technologies

| Technologie | Rôle |
|---|---|
| React et Vite | Interface web |
| Caddy | Reverse proxy |
| FastAPI, Python et Pydantic | API REST et validation des données |
| LangGraph | Orchestration du dialogue par états |
| Ollama et Qwen2.5:3b | Classification locale en complément des règles TALN |
| PyMuPDF | Extraction du contenu des PDF |
| BGE-M3 | Vectorisation multilingue des textes |
| Qdrant | Stockage vectoriel et recherche hybride |
| Redis | Mémoire temporaire des sessions |
| PostgreSQL | Comptes et historique persistant |
| Faster-Whisper | Reconnaissance vocale (ASR) |
| eSpeak NG | Synthèse vocale locale de secours (TTS) |
| Geolocation API | Position géographique via le navigateur | 
| OpenStreetMap (facultatif) | Affichage cartographique et recherche explicite d'un repère |
| Docker Compose | Déploiement local des services |

## Fonctionnement

1. L'utilisateur décrit la situation par écrit ou par la voix (Whisper transcrit l'audio).
2. Les règles TALN identifient les observations et l'intention ; Qwen est sollicité si nécessaire.
3. LangGraph contrôle les étapes du dialogue et pose les questions adaptées. Redis conserve l'état de la session.
4. La base documentaire Qdrant aide à retrouver les sources de référence. Les gestes opérationnels nécessitent une fiche vérifiée et signée.
5. Le système prépare un bilan des informations déclarées, exportable en PDF.

La chaîne documentaire prépare les PDF de l’ERC, du CICR et de l’IFRC : extraction, découpage, vectorisation et indexation. La recherche combine le sens des textes et les mots-clés. La couverture du corpus dépend du résultat de l’indexation, consultable dans l’audit documentaire.

## Méthodologie par sprints

| Sprint | Travail |
|---|---|
| Sprint 0 | Analyse des besoins et conception de l'architecture |
| Sprint 1 | Mise en place de Docker, API et bases de données |
| Sprint 2 | Préparation, vectorisation et indexation des documents dans Qdrant |
| Sprint 3 | Développement de l'agent, interface, voix, comptes, bilans et tests |

## Sécurité et limites

- Inférence et données traitées localement ; services isolés par les réseaux Docker. La carte externe est désactivée par défaut. L'utilisateur peut choisir de transmettre les coordonnées affichées ou un repère à OpenStreetMap ; Internet est alors requis. Le bilan et le dialogue restent locaux.
- Le LLM sert à comprendre les messages, pas à improviser des consignes médicales.
- Validation des entrées, vérification de l'applicabilité et de la signature des fiches, arrêt du guidage en cas de doute.
- Protection des comptes et des archives, avec contrôle d'accès par utilisateur.
- Les tests de classification, dialogue et sécurité sont techniques. Une validation par des professionnels reste nécessaire avant tout usage clinique.

## Organisation du dépôt

Les branches conservent les différentes étapes du développement : `main`, `feature/qdrant` et `agentAi`. Ce README décrit la version complète issue de `agentAi`, et non les fonctionnalités disponibles à chaque sprint.

## Installation et lancement

Prérequis : Git, Docker Desktop et PowerShell sous Windows.

```powershell
git clone --branch agentAi https://github.com/El-Ghazrani-jihane/MedAI.git
cd MedAI
Copy-Item .env.example .env
```

Configurer le mot de passe PostgreSQL dans le fichier `.env` local avant de lancer l'installation.

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\setup-medai.ps1
```

Le premier démarrage télécharge les modèles locaux et prépare le corpus documentaire ; il peut prendre du temps. Pour une installation sans la source IFRC, utiliser l'option `-SkipIFRC`. Pour un environnement déjà configuré, les options `-SkipIFRC -SkipModels` évitent ces téléchargements. Ne pas remplacer le fichier `.env` ni supprimer les volumes existants lors d'une mise à jour.

| Service | Adresse locale |
|---|---|
| Application | http://127.0.0.1:5173/ |
| Documentation API | http://127.0.0.1:8000/docs |
| Qdrant | http://127.0.0.1:6333/dashboard |
| État des services | http://127.0.0.1:5173/v1/health |

## Vérification

Une fois les services démarrés :

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\verify-medai.ps1 -AvecModeles
powershell -ExecutionPolicy Bypass -File .\scripts\test-scenarios.ps1
```

Ces tests permettent de vérifier les services et les six parcours conversationnels fictifs. Ils ne constituent pas une certification médicale.

## Documentation technique

Les procédures détaillées sont accessibles dans la branche [agentAi](https://github.com/El-Ghazrani-jihane/MedAI/tree/agentAi) :

- [Base documentaire et Qdrant](https://github.com/El-Ghazrani-jihane/MedAI/blob/agentAi/QDRANT_SPRINT2.md)
- [Agent conversationnel](https://github.com/El-Ghazrani-jihane/MedAI/blob/agentAi/AGENT_MEDAI.md)
- [Scénarios et tests](https://github.com/El-Ghazrani-jihane/MedAI/blob/agentAi/SCENARIOS_MEDAI.md)
- [Simulations pédagogiques](https://github.com/El-Ghazrani-jihane/MedAI/blob/agentAi/FORMATION_MEDAI.md)
- [Bilans PDF](https://github.com/El-Ghazrani-jihane/MedAI/blob/agentAi/MEDAI_BILAN.md)
