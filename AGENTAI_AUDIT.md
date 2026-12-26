# MedAI 3.0 — branche agentAi

## Installation sans réindexation
Depuis le dossier MedAI local, sur agentAi :
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\update-medai-chat.ps1
```
Ce script reconstruit l'API et l'interface et contrôle la version 3.0.0,
Qdrant, Redis, PostgreSQL, les comptes via le proxy HTTP sans cookies et
le temps du NLP. Il ne supprime ni les volumes ni les PDF ; il ne télécharge
pas de nouveau modèle. La première reconstruction peut installer les
dépendances Presidio et eSpeak NG.
Si les services de stockage sont arrêtés, démarrer d'abord
`docker compose up -d postgres redis qdrant`. Conserver .env et ses paramètres
ASR_ENABLED / WITH_ASR ainsi que le modèle Ollama installé.
Ouvrir http://127.0.0.1:5173/ puis Ctrl+F5.

## Parcours
- Sans compte : saisir une description ou parler directement. La session
  temporaire est disponible sans mot de passe.
- Avec compte : inscription (12 caractères minimum), connexion, choisir
  puis démarrer une session. L’historique automatique est configurable dans Confidentialité.
  L'archive est privée, en lecture seule, et supprimable ; pas de GPS ni de
  consignes cliniques archivés. Éviter toute donnée permettant d'identifier
  une victime. Le jeton opaque expire et est révocable ; mot de passe haché.
  Pour les navigateurs intégrés ne conservant pas les cookies, le jeton
  Bearer est gardé en mémoire et sessionStorage (pas localStorage).
- À la voix : microphone, arrêter, transcription locale Whisper, envoi
  automatique au même LangGraph que le texte. Le texte reconnu apparaît dans
  la conversation. Une observation issue de l'ASR est confirmée par oui/non,
  oralement ou par écrit avant d'être enregistrée ; les boutons restent
  facultatifs pendant la collecte du bilan. Les consignes cliniques restent
  verrouillées tant que les fiches nécessaires ne sont pas signées.
- Les réponses fixes non cliniques sont lues par eSpeak NG local ; le bouton
  Écouter permet de relancer le son quand le navigateur bloque l'autoplay.
  La voix arabe générique n'est pas une preuve de qualité en darija.
  Le guidage clinique exige toujours un fichier audio signé.
- GPS : demande de permission à l'ouverture, affichage des coordonnées si
  accord, repère manuel sinon. Aucun GPS inventé. Le bilan reste distinct
  de l'historique.
- Interface responsive, bleu nuit, violet et menthe ; urgence toujours
  visible, compte et historique distincts, conversation au premier plan.

## Comparaison avec le cahier des charges
| Exigence | État dans le code | Reste à faire / preuve |
|---|---|---|
| Canal web/mobile, grand public | Interface web responsive, mode invité | Test d'accessibilité avec utilisateurs et appareil mobile |
| Appel et haut-parleur dès ouverture | Bandeau avant la session, liens tel:, rappel fixe | Numéros et disponibilité à confirmer auprès des autorités locales avant déploiement réel |
| TALN, six intentions | Règles multilingues + classification locale zero-shot structurée Qwen, pas de texte clinique généré | Corpus FR/ar/darija indépendant, mesures précision/rappel, ambiguïtés ; NER limité aux entités explicitement déclarées |
| RAG strict et données | Extraction PDF, index hybride BGE-M3 dense+sparse ; collections documentaire et clinique séparées ; sélection exacte par métadonnées et contrôle de signature | Index documentaire ≠ protocole validé. Relecture/approbation humaine par professionnel habilité, versions, traductions validées, publication signée ; vérifier le nombre exact local via health |
| LangGraph déterministe | Route, classify, resolve, render ; Pydantic ; vérification applicable/signature, révision anti-rejeu | Cas cliniques exhaustifs et évaluation de sûreté ; gestes jamais inventés |
| Bilan secouriste | Victime, conscience, respiration, circonstances déclarées, appel, localisation | Compléter et valider la structure avec les professionnels ; pas de diagnostic |
| ASR et TTS | Whisper local et transcription réellement envoyée ; confirmation des observations ; voix locale de l'appareil ou eSpeak local des phrases fixes | Mesures de reconnaissance bruit/stress FR/ar/darija, qualité TTS et tests micro réels ; sélection clinique explicite et audio signé à valider |
| GPS automatique | Permission navigateur à l'ouverture, repère manuel, affichage | Test GPS navigateur/appareil réel et HTTPS certifié |
| Presidio et Pydantic | Deux PatternRecognizer Presidio pour courriel/téléphone, secours par regex ; contrats Pydantic et sorties fixes | Ce n'est pas une anonymisation exhaustive : noms/adresses/identifiants complexes et évaluation multilingue restent à couvrir |
| Docker souverain | Réseaux internes, API/Ollama/Qdrant/Postgres/Redis séparés, volume modèles, téléchargements explicites | Audit réseau/egress, images figées, gestion secrets et capacité CPU/GPU |
| Caddy TLS/rate limiting/auth | Caddy TLS interne pour HTTPS local ; limite de taille, CSP ; API vérifie Bearer opaque et rate limit Redis | TLS de production : certificat reconnu, limiter les accès diagnostics, politique de rate limiting et d'authentification au proxy lui-même. Pas de JWT au proxy actuellement. |
| Modèles | BGE-M3, Qwen2.5:3b local (CPU/RAM adaptés), Whisper | 14B/GPU option du cahier des charges, à mesurer sur machine adaptée ; pas de téléchargement automatique |
| Authentification/historique | Optionnel, OAuth non requis, jetons opaques révocables, archives par propriétaire | Test HTTP dans la vraie installation, revue sécurité XSS/sessionStorage/expiration et confidentialité |
| Validation clinique | Non certifiée ; aucun passage documentaire ne devient une consigne | Blocage indispensable jusqu'à une validation clinique externe réelle |

## Vérifications
```powershell
docker compose exec -T api python -m app.diagnostics check-accounts-http
docker compose exec -T api python -m app.diagnostics check-asr
docker compose --profile rag run --rm knowledge status
```
Consulter également /v1/health sur le frontend. Les champs tts_ready et
presidio_patterns_ready sont présents en v3. Le test audio par silence
ne mesure pas la justesse de la transcription. Si le nombre de protocoles
cliniques est zéro, aucun geste de secours ne peut être fourni automatiquement ;
le chat recueille les observations et aide à les transmettre. Une interface
professionnelle ne constitue ni une certification ni un dispositif médical
validé. Ne pas utiliser ce prototype en situation réelle avant validation.

### Résultats des tests de développement
- 29 tests API réussis, 1 ignoré (décodeur ASR facultatif absent dans
  l'environnement de développement). SQLite temporaire, Qdrant mémoire,
  fixtures de signature strictement techniques.
- Build Vite réussi ; test DOM sur le bundle compilé avec vraie API locale
  et cookies ignorés : inscription, envoi de messages, fermeture,
  historique, déconnexion et reconnexion.
- Test DOM de la chaîne micro -> transcription -> message -> réponse avec
  microphone et ASR simulés. Ce test ne mesure pas Whisper réel ni le son
  eSpeak ; ils restent à vérifier dans Docker sur le PC de l'équipe.

### Interface v3.2

Inscription et connexion hors de l'espace de discussion. L'historique et
la déconnexion résident dans la navigation latérale, rendue uniquement
pour les comptes. La préférence Texte/Voix (non sensible) est conservée
localement. Le microphone reste indépendant. Vérifier sur chaque appareil
la voix locale et la lecture effective ; les étapes cliniques exigent
toujours l'audio approuvé. La qualité de la darija dépend de la voix installée.
