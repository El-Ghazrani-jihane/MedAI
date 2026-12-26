# MedAI — Conversation et comptes facultatifs

## Mise à jour (Windows, branche agentAi)

Pour MedAI 3.2, utiliser la procédure suivante.

Si les modèles et les trois PDF sont déjà indexés, il ne faut **ni** relancer
le script d'installation complet, ni télécharger BGE-M3, Qwen ou Whisper.

```powershell
git switch agentAi
git pull origin agentAi
powershell -ExecutionPolicy Bypass -File .\scripts\update-medai-chat.ps1
```

La dernière commande crée des comptes et une conversation entièrement
fictifs dans PostgreSQL, vérifie la persistance et l'isolation des
propriétaires, puis supprime exclusivement ses propres données de test.
Elle crée au besoin les nouvelles tables, sans modifier les tables
existantes. Ne jamais utiliser `docker compose down -v`.

Pour exécuter les tests complets, sans recalculer les embeddings :

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\verify-medai.ps1
```

## Utilisation

Ouvrir http://127.0.0.1:5173. Les numéros d'urgence restent affichés
indépendamment de l'état du compte.

### Mode invité

- Saisir directement un message dans la zone de conversation, ou ouvrir
  une session pour utiliser le microphone.
- MedAI identifie une situation possible (règles NLP puis classification
  locale structurée par Ollama si nécessaire).
- Confirmer le scénario par le bouton ou par « oui » dans le dialogue.
  Une fiche applicable et signée doit être vérifiée avant tout guidage ; sinon, le dialogue prépare les observations et le bilan.
- Répondre aux questions successives, par exemple « C'est un adulte »,
  « Il me répond », « Il respire normalement ». Les réponses courtes
  explicites en français, arabe et darija sont prises en charge.
- Le chatbot affiche la synthèse des observations déclarées. Le formulaire
  latéral et la position GPS restent facultatifs ; le bilan est copiable.
- Les messages invités ne sont pas archivés dans PostgreSQL. La session
  opérationnelle Redis expire après 30 minutes d'inactivité.

### Mode compte

1. Depuis l’accueil, choisir **Créer un compte** (adresse e-mail et mot
   de passe d'au moins 12 caractères) ou **Se connecter**.
2. L’authentification est une page dédiée, sans navigation de l’application. Au retour, le menu latéral affiche les conversations. L’historique est automatique pour les nouvelles sessions connectées ; il peut être désactivé dans **Confidentialité**, sans question à chaque session.
3. Discuter normalement, par texte ou via la transcription vocale à confirmer.
4. Terminer la session. Dans le menu latéral, choisir une conversation pour la consulter ou la supprimer. Les archives sont retrouvées après reconnexion. Le bouton **Se déconnecter** est uniquement dans le menu latéral ; celui-ci disparaît après déconnexion.

Les archives sont en lecture seule. Pour une nouvelle urgence, ouvrir une
nouvelle session plutôt que reprendre des observations anciennes.
Une connexion n'est jamais requise pour accéder au mode invité.

### Réponses vocales

Le choix **Texte / Voix** est indépendant du microphone. Le mode Texte
(par défaut) ne lit aucun message et arrête immédiatement la lecture en
cours. Le mode Voix lit automatiquement les nouvelles réponses : une voix
installée sur l'appareil est préférée si elle est déclarée locale et
correspond à la langue, sinon le serveur utilise eSpeak NG en local.
L'accent et la qualité dépendent des voix disponibles, notamment en darija.
Les consignes cliniques ne sont jamais synthétisées : seulement leur
enregistrement signé et contrôlé, si disponible. Aucun nouveau modèle
vocal n'est nécessaire.

## Architecture

```mermaid
flowchart TD
  A[React : message / microphone / formulaire] --> B[FastAPI]
  B --> C[Redis : session active et révision]
  B --> D[LangGraph : compréhension et transitions]
  D --> E[NLP : règles puis Ollama local, classification uniquement]
  D --> F[Registre des fiches signées / Qdrant]
  D --> G[Réponse déterministe : question, bilan ou étape approuvée]
  G --> A
  B --> H{Compte + consentement à l'archive ?}
  H -->|Oui| I[PostgreSQL : historique privé]
  H -->|Non| J[Pas d'archive durable]
```

- `medai_accounts` : compte et hachage scrypt salé du mot de passe.
- `medai_account_tokens` : empreinte SHA-256 du jeton aléatoire de connexion,
  révocable et limité à 24 h.
- `medai_conversations` : archives appartenant à un compte.
- `medai_conversation_messages` : échanges ordonnés par révision.
- Le cookie de compte est HttpOnly et SameSite=Strict, Secure en HTTPS ou
  hors développement. Les écritures liées au compte nécessitent
  `X-MedAI-Action: 1` ; CORS n'est pas ouvert. Les requêtes de connexion
  ont leur propre limite de débit.
- Toutes les lectures et suppressions d'archives sont filtrées par le
  propriétaire authentifié côté serveur. Les jetons de session active
  restent distincts des jetons de compte.
- Les coordonnées issues du formulaire GPS, les circonstances saisies dans
  le formulaire et les consignes cliniques affichées ne sont pas archivées.
  La réduction des emails et numéros dans les messages ne garantit pas
  une anonymisation complète : ne pas saisir d'identité ni d'adresse
  de patient, même dans le chat.
- Les archives peuvent comporter des informations médicales sensibles.
  L'archivage est facultatif et limité à 200 révisions par session ; l'écran
  liste les 100 conversations les plus récentes. Une absence d'archive ou
  un échec de persistance est signalé sans bloquer le dialogue de secours.

## API

| Méthode | Chemin | Rôle |
| --- | --- | --- |
| POST | /v1/accounts/register | Inscription locale |
| POST | /v1/accounts/login | Connexion locale |
| GET | /v1/accounts/me | Compte courant |
| POST | /v1/accounts/logout | Révocation du jeton |
| GET | /v1/history | Liste privée |
| GET | /v1/history/{id} | Détail privé |
| DELETE | /v1/history/{id} | Suppression privée |

L'API de session existante accepte désormais `save_history` (false par
défaut) à la création. Le champ `history_saved` précise le résultat de
l'archivage ; ne pas le confondre avec une validation clinique.

## Avant un déploiement réel

Le compte est un prototype local : il ne comprend pas de service d'envoi
de mails, vérification d'adresse, récupération de mot de passe, ni dispositif
complet de gouvernance des données de santé. Il faut une politique de
rétention, de suppression des comptes, des sauvegardes chiffrées, TLS,
une revue de sécurité et une revue réglementaire avant un pilote réel.

La grille à remettre au validateur est dans [data/fiches/REVUE.md](data/fiches/REVUE.md). Les six dossiers de revue produits par Qdrant sont disponibles localement
dans `data/knowledge/review/`. Ils contiennent des candidats documentaires,
pas des gestes validés. Le professionnel habilité complète les conditions
d'entrée et les transitions, relit le texte et les traductions, vérifie
les références, puis signe la fiche selon [AGENT_MEDAI.md](AGENT_MEDAI.md).
La publication vers `medai_protocols_v1` reste réservée exclusivement
aux fiches dont la signature et les références sont vérifiées. Aucun
LLM ne rédige une consigne clinique de remplacement.

**Mise à jour v3 (agentAi)** : le cookie HttpOnly est complété par un jeton
Bearer révocable, conservé dans sessionStorage (pas localStorage) lorsque
le navigateur intégré bloque les cookies. La connexion est confirmée par
GET /v1/accounts/me, et les sessions archivées utilisent ce même jeton.
Voir AGENTAI_AUDIT.md pour les limites et la sonde HTTP réelle.
