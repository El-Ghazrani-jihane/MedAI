# MedAI 2.2 — authentification visible et dialogue réactif

## Mise à jour

Depuis la branche `feature/qdrant`, si Docker Desktop et les services
de stockage sont déjà démarrés :

```powershell
git pull origin feature/qdrant
powershell -ExecutionPolicy Bypass -File .\scripts\update-medai-chat.ps1
```

Le script reconstruit API et frontend et recrée uniquement API, frontend,
proxy et Ollama. Il contrôle le numéro de version servi par HTTP,
l'authentification, PostgreSQL et mesure deux tours de dialogue. Il ne
télécharge aucun poids de modèle, ne relance aucune vectorisation et ne
supprime aucun volume. Utiliser `-NoRebuild` pour refaire les contrôles seuls.

Ouvrir http://127.0.0.1:5173/?v=2.2.0 et faire Ctrl+F5. Le pied de page
affiche **MedAI 2.2.0**. Le précédent service worker ne conserve plus
l'ancien écran ; cette version nécessite l'API locale et ne présente pas
un faux service utilisable hors ligne. Utiliser toujours le même hôte :
localhost et 127.0.0.1 ne partagent pas nécessairement les cookies.

## Connexion

Les boutons **Se connecter** et **Créer un compte** sont visibles en haut
de la page et dans la zone d'accueil. L'inscription demande un e-mail, un
mot de passe d'au moins 12 caractères et sa confirmation.
Après connexion, le compte est affiché et l'utilisateur peut choisir
de conserver sa prochaine conversation. Le mode invité est toujours
accessible, sans inscription. Les historiques existants restent intacts.

## Pourquoi le dialogue pouvait être lent

1. Ollama était configuré avec `OLLAMA_KEEP_ALIVE=0`, donc déchargeait
   le modèle à la fin d'une inférence. Par défaut, MedAI le conserve
   maintenant deux minutes après l'inférence, sans préchargement forcé.
   Voir [FAQ officielle Ollama](https://docs.ollama.com/faq).
2. Le classifieur NLP utilise d'abord des expressions précises et
   normalisées en français, arabe et darija. Les réponses explicites et
   les actions de bilan sont déterministes, sans inférence.
3. Seuls les messages que les règles ne reconnaissent pas nécessitent
   Ollama. Son contexte est court (2048), et la sortie se limite à une
   étiquette de scénario structurée.
4. Le dialogue interactif attend l'inférence au maximum quatre secondes
   par défaut. Si le modèle est occupé, indisponible ou dépasse le délai,
   MedAI demande une clarification ou une sélection. Il ne produit jamais
   de consigne médicale libre. Un seul calcul IA interactif peut être en
   vol par processus ; aucun tour ultérieur ne reprend un résultat tardif.
5. Le délai indiqué sous la réponse est mesuré côté API et n'inclut pas la
   latence du navigateur. Quatre secondes est le budget **d'inférence**,
   pas une garantie de latence totale sur tous les matériels.

Réglages facultatifs dans le fichier .env **local** :

```dotenv
CHAT_INTENT_TIMEOUT_SECONDS=4
OLLAMA_KEEP_ALIVE=2m
```

Si la RAM est insuffisante, réduire la rétention du modèle, par exemple
à 30s. Le mode règles demeure disponible indépendamment d'Ollama.
Ne pas modifier ces réglages sans recréer les services concernés.
Le diagnostic `docker compose exec -T api python -m app.diagnostics
check-ollama` conserve son délai moteur plus long pour réellement tester
l'inférence. La règle de sécurité reste intacte : seules les fiches
approuvées et signées peuvent fournir une consigne clinique active.
