# MedAI — agent déterministe et intégration locale

**Prototype académique, non certifié pour un usage clinique.** Ce lot réalise
l'architecture des Sprints 0/1/2. Il n'approuve aucune instruction médicale.
Les six dossiers de relecture restent des brouillons ; la collection
`medai_protocols_v1` est volontairement vide jusqu'à une véritable approbation.
La présence de sources reconnues n'est pas une validation du contenu, du
graphe, des âges, des traductions ni du contexte local.

## Architecture

```mermaid
flowchart TD
    A[React PWA: numéros, texte, micro, GPS avec consentement] --> B[Caddy]
    B --> C[FastAPI /v1]
    C --> D[LangGraph: route, classify, resolve, render]
    D --> E[Ollama Qwen2.5: classification JSON seulement]
    D --> F[Qdrant: index exact des fiches]
    F --> G[Registre local des fiches signées]
    G --> H[Vérifier signature, version, sources, conditions, langue]
    H --> I[Étape signée ou message fixe de repli]
    D --> R[Redis: session temporaire et révision]
    C --> P[PostgreSQL: compteurs agrégés optionnels]
    C --> V[Whisper local optionnel]
    J[PDF ERC / CICR / IFRC] --> K[BGE-M3 dense + sparse]
    K --> L[Qdrant documentaire: non validé]
    L --> M[Relecture humaine]
    M --> G
```

Le LLM ne reçoit pas de fiches, ne choisit pas une étape et ne donne pas de
consigne. Une suggestion est confirmée par un bouton explicite. Les filtres
Qdrant de l'agent sont exacts (scénario, grand public, âge, statut validé,
clinical_use=true) et doivent renvoyer **une seule** fiche. Pas de recherche
sémantique pour sélectionner une action médicale. Les conditions d'entrée,
transitions, choix, textes, éventuels audios et métronome sont signés.
Les nouvelles observations interrompent le guidage. Aucun choix automatique
sur timeout, aucun repli vers une autre langue ou un autre âge.

## Démarrage Windows / Docker Desktop

Dans le dépôt MedAI, garder le fichier .env local et les volumes existants.

```powershell
git switch feature/qdrant
git pull origin feature/qdrant
docker compose up -d --build
docker compose --profile rag build knowledge
docker compose ps
```

Ne jamais utiliser `docker compose down -v` pour cette mise à jour.

- Interface : http://localhost:5173
- HTTPS local : https://localhost:8443 (CA locale Caddy à approuver sur
  le poste de test, ne pas contourner les avertissements TLS).
- API de développement : http://localhost:8000/docs
- Dashboard Qdrant : http://localhost:6333/dashboard
- Statut : http://localhost:5173/v1/health
- PostgreSQL : http://localhost:8000/health/postgres

Les ports de développement sont liés à localhost seulement. Les réseaux de
données et d'inférence sont internes ; la porte d'entrée web et les jobs
explicites de téléchargement constituent les surfaces réseau séparées.
Ne pas ouvrir ces ports au réseau public. Un vrai déploiement nécessite
un audit de sécurité, un certificat de confiance et une configuration locale
des accès. Les boutons tel: ne déclenchent aucun appel automatiquement.

### Qdrant et le troisième document

Voir [QDRANT_SPRINT2.md](QDRANT_SPRINT2.md). Si le PDF IFRC est encore
corrompu (la copie originale l'était), exécuter :

```powershell
.\scripts\prepare-ifrc.ps1
docker compose --profile rag run --rm knowledge extract
docker compose --profile rag run --rm knowledge index
docker compose --profile rag run --rm knowledge review
docker compose --profile rag run --rm knowledge audit
```

Si les 472 points anciens sont déjà présents et identiques, ils ne sont
pas recalculés. L'IFRC nécessite de nouveaux embeddings locaux et du temps.
Les chapitres IFRC sont des références de formateurs, pas des fiches publiques
validées. `audit.json` comporte les points attendus, présents et manquants,
les sources, les scénarios et l'état du manifeste.

### Ollama — facultatif au démarrage

En l'absence de modèle ou de service, les règles et les boutons fonctionnent.
Qwen2.5:14b reste le modèle retenu dans la conception (RAM/VRAM à mesurer).
Télécharger uniquement les poids avec le job dédié, puis démarrer l'inférence
sur le réseau privé (ne pas faire tourner les deux services simultanément).

```powershell
docker compose --profile llm stop ollama
docker compose --profile models run --rm --no-deps ollama-model
docker compose --profile llm up -d ollama
```

Le statut `ollama_model_ready` vérifie que le modèle configuré figure dans
les modèles locaux. Si le matériel est insuffisant, l'équipe peut choisir
explicitement un modèle plus petit dans .env et comparer ses performances ;
aucun changement de modèle n'est effectué automatiquement.

### Voix locale — optionnelle

Télécharger les poids du modèle multilingue faster-whisper small via le
job isolé (sans document, audio utilisateur ni .env montés).

```powershell
docker compose --profile models run --rm --no-deps whisper-model
```

Ajouter les valeurs suivantes au .env local, puis reconstruire l'API :

```
WITH_ASR=1
ASR_ENABLED=true
```

```powershell
docker compose up -d --build api
```

Le navigateur enregistre au maximum 20 s, l'API accepte 4 Mo et vérifie la
durée décodée (30 s max). Le texte transcrit doit être relu avant envoi.
Aucune reconnaissance vocale cloud du navigateur. Les audios sont temporaires
(tmpfs). La qualité de transcription FR/AR/darija doit être évaluée sur des
enregistrements consentis. Pas de TTS libre : seuls les audios préenregistrés
référencés par une fiche signée et leur SHA-256 sont servis. Le métronome
Web Audio n'est disponible que lorsque sa fréquence a été approuvée dans
l'étape signée. Aucun audio ni métronome clinique actif dans ce lot.

## Validation humaine des fiches

1. `knowledge review` génère les dossiers documentaires pour les six
   scénarios. Le professionnel de secourisme doit consulter les pages,
   schémas, variantes d'âge et différences entre contextes.
2. Renseigner le modèle de fiche en utilisant le schéma JSON :
   `docker compose --profile rag run --rm --no-deps knowledge protocol-schema`.
   Chaque étape doit avoir des références exactes (UUID chunk, SHA-256 du PDF,
   page physique), textes et choix relus dans chaque langue, conditions
   d'entrée et transitions. Une phrase courte (15 mots maximum).
3. Un responsable habilité configure le fichier local
   `data/config/trusted_reviewers.json` avec les clés publiques Ed25519 de
   professionnels dûment identifiés. Format : objet dont la clé est
   l'identifiant du validateur et la valeur contient `reviewer` (nom exact
   de la fiche) et `public_key` (32 octets bruts en Base64). Le dépôt livre
   uniquement un exemple vide (trusted_reviewers.example.json). Le registre
   réel est ignoré par Git et doit être provisionné localement. Cette liste est une décision humaine, pas un annuaire
   supposé fiable. Ne jamais partager la clé privée ni l'enregistrer dans Git.
4. Le validateur confirme la relecture et signe hors ligne. L'utilitaire
   `python -m app.guardrails.sign_protocol` est utilisable avec Python et les
   dépendances API installées localement, depuis api/. Il exige le payload,
   --private-key, --trusted-keys, --key-id, --output-directory et
   --attest-reviewed. La fiche doit déjà avoir été réellement examinée.
   La signature est calculée sur la représentation JSON canonique Pydantic.
5. Placer l'enveloppe signée sous
   `data/fiches/approuvees/<fiche_id>__<version>.json`. Publier **uniquement**
   ces métadonnées (pas de vecteur factice ni de texte dans l'index clinique) :

```powershell
docker compose --profile rag run --rm knowledge publish-protocol /data/fiches/approuvees/<fiche_id>__<version>.json
```

Le worker contrôle les références exactes dans la collection documentaire.
Aucune version active concurrente n'est publiée automatiquement. Un retrait
supervisé d'une ancienne version est nécessaire avant son remplacement.
Chaque tour reverifie signature, date de validité, version, sources et
conditions. Si une fiche disparaît, a changé ou n'est pas applicable :
arrêt du guidage et renvoi aux secours. Aucun indicateur Qdrant "green" ne
signifie que le protocole est médicalement validé.

Les numéros 141/15 sont corroborés par le Bulletin officiel marocain 7254 bis
(7 décembre 2023) et le 112 est indiqué comme urgence mobile dans le guide du
Ministère de la Santé (orientation police/gendarmerie, pas un SAMU garanti).
À reconfirmer avec les intervenants locaux avant tout pilote réel :
- https://documentationjuridiquemarocaine.gov.ma/ar/bo-en-ligne/view/37264#page=159
- https://www.sante.gov.ma/Publications/Guides-Manuels/Documents/GES-%20site%20MS.pdf#page=20

## API et données

| Endpoint | Fonction |
| --- | --- |
| POST /v1/sessions | Ouvre une session et retourne un jeton opaque, numéros fixes |
| GET /v1/sessions/{id} | Vue courante vérifiée |
| POST /v1/sessions/{id}/messages | Texte, sélection, choix explicite, répétition, confirmation d'appel |
| POST /v1/sessions/{id}/observations | Déclarations du témoin : âge, conscience, respiration, circonstances |
| POST /v1/sessions/{id}/position | GPS sur consentement ou repère |
| GET /v1/sessions/{id}/bilan | Bilan factuel, pas de diagnostic |
| POST /v1/sessions/{id}/transcribe | ASR local facultatif |
| GET /v1/sessions/{id}/audio | Audio approuvé de l'étape courante |
| DELETE /v1/sessions/{id} | Suppression session |
| GET /v1/health | Disponibilité technique des services |

Les sessions Redis expirent après 30 min d'inactivité ; le jeton est haché,
vérifié pour chaque accès, et une révision CAS empêche le passage de deux
réponses concurrentes. Les données sensibles restent en mémoire/Redis, sans
sauvegarde Redis active. En mode invité, le texte libre n'est pas conservé comme historique ;
le bilan ne contient que les observations explicitement déclarées et les
étapes confirmées (ce n'est pas une preuve d'exécution des gestes).
Le navigateur ne sauvegarde pas les jetons de session active, le GPS ni les messages en stockage durable ; le jeton du compte est un cookie HttpOnly limité dans le temps.
depuis MedAI 2.2, l'ancien service worker est retiré pour empêcher l'affichage d’une interface obsolète.

L'API ne journalise pas les corps ni les chemins de session ; le rate limit
Redis utilise un hash d'adresse temporaire, pas une anonymisation officielle.
Les regex réduisent emails/numéros dans le texte, mais ne constituent pas
une anonymisation Presidio complète. PostgreSQL est conservé ; les compteurs
journaliers agrégés sont optionnels : après démarrage, exécuter
`docker compose exec api python -m app.services.metrics` puis activer
`METRICS_ENABLED=true` et recréer l'API. Rétention des compteurs 30 jours.
Le compte facultatif de MedAI permet désormais l'archivage consentant des échanges non cliniques dans PostgreSQL. Ces échanges peuvent néanmoins contenir des informations médicales sensibles : voir [CHAT_COMPTES.md](CHAT_COMPTES.md) pour les limites de confidentialité et les endpoints. Sans consentement, aucun dialogue durable n'est créé.

**Attention sécurité Git :** le .env est déjà suivi dans l'historique du dépôt.
Ne pas y partager de secrets supplémentaires. Sauvegarder localement,
remplacer les identifiants potentiellement exposés et organiser la
désindexation/nettoyage d'historique séparément avec l'équipe.

## Tests et évaluation

```powershell
.\scripts\verify-medai.ps1
# Option si le modèle BGE-M3 est déjà téléchargé :
.\scripts\verify-medai.ps1 -AvecEmbeddings
docker compose run --rm --no-deps -v "${PWD}/eval:/eval:ro" api python /eval/evaluate_intents.py
```

Après installation du LLM, lancer le même évaluateur avec --with-ollama.
Le jeu initial est synthétique (48 exemples FR/AR/darija). Les règles seules
ont obtenu 42/48 soit 87,5 % ; l'objectif 95 % n'est pas atteint. Il faut un
jeu indépendant de 150 messages minimum, mesurer rappel des urgences
critiques, latence sur matériel réel et erreurs ASR. Aucun chiffre de
performance clinique n'est revendiqué.

Tests effectués dans un environnement Python/Node : 12 tests d'ingestion et
Qdrant, 8 tests du graphe, des signatures, de l'API et des garde-fous.
Vérification des 472 passages réels ERC/CICR dans un Qdrant local persistant
avec vecteurs synthétiques : 472/472 présents, 0 réindexation nécessaire,
protocole clinique vide ; le filtre ERC sélectionne page 23. Build Vite
réussi. Le moteur Docker du poste Windows, le serveur Qdrant TCP, la
transcription réelle, le modèle Ollama 14B, PostgreSQL et Redis réels
n'ont pas été lancés dans cet environnement de test. Réaliser le script de
vérification sur le poste pilote.

Voir [CHAT_RAPIDE.md](CHAT_RAPIDE.md) pour le budget d'inférence interactif de quatre secondes et le test sur le poste Windows.

REST plutôt que WebSocket pour le prototype ; sécurité et qualité clinique
avant déploiement réel. Les fiches ne seront pas activées avant approbation.
