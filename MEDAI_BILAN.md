# MedAI 3.4 — Dialogue et bilan de transmission

## Personne concernée

Le chatbot s'adresse au grand public, aussi bien à une personne décrivant sa
propre urgence qu'à un témoin. Le NLP repère les formulations explicites en
français, arabe et darija ; si le référent est incertain, le dialogue demande
une précision. La reconnaissance vocale d'une réponse est confirmée avant
enregistrement. Le scénario proposé reste une intention à confirmer, pas un
diagnostic. Le changement de personne réinitialise les observations et le
guidage. Une session concerne une seule personne ; créer une nouvelle session
pour un autre patient facilite la séparation des informations.

LangGraph distingue les questions adressées à la personne elle-même et
celles adressées au témoin. La conscience n'est pas auto-évaluée. Le
classifieur ne génère pas de gestes. Les fiches signées pour le témoin
(audience `grand_public`) ne sont pas automatiquement réutilisées pour
l'auto-secours : une fiche signée spécifiquement applicable à ce dernier
(audience `grand_public_auto_secours`) est indispensable. Aucun protocole
n'est activé lorsque la personne, la situation ou les conditions requises
restent inconnues. La couverture documentaire ne constitue pas une
validation clinique. Voir [GUIDAGE_A_VALIDER.md](GUIDAGE_A_VALIDER.md).

## Bilan et PDF

Le rapport de transmission rassemble les faits déclarés (personne concernée,
situation confirmée, âge, réponse aux sollicitations si observée par un
témoin, respiration, circonstances, appel déclaré, GPS de l'appareil, repère,
horodatage UTC, étapes de fiche confirmées si disponibles). Le GPS de
l'appareil ne prouve pas la localisation de la victime. Une étape confirmée
dans le dialogue ne prouve pas sa réalisation. Les valeurs inconnues restent
identifiées comme telles.

Il peut être lu au médecin régulateur pendant l'appel ou remis aux secours,
sans attendre le document pour appeler. Il n'est ni un diagnostic, ni un
dossier médical, ni un rapport professionnel certifié. Aucun envoi à un
hôpital et aucune création de dossier patient ne sont automatiques.

Le bouton « Télécharger le PDF » est disponible pendant la session,
y compris sans compte. Le même modèle A4 et le même emblème que
l'application sont utilisés dans toutes les langues (arabe standard pour
les intitulés de transmission en darija). La génération est locale, sans
service externe. Le téléchargement nécessite le jeton de la session et
la révision courante ; la réponse interdit la mise en cache. Télécharger
avant de terminer la session. Les données de santé et de localisation doivent
rester confidentielles.

## Historique des bilans et titres (3.4.0)

L'icône de document avec horloge à droite des commandes Texte/Voix ouvre
la liste sans fermer la conversation active ni la sidebar. Les titres sont
construits par un vocabulaire contrôlé et les observations de la discussion,
sans appel supplémentaire au LLM et sans recopier de nom, adresse ou
diagnostic. Exemple : « Brûlure à la main » et
`MedAI - Bilan - Brûlure à la main.pdf`. Les titres restent déclaratifs :
si le contexte est insuffisant, le système reste général. Les fichiers
identiques de nom restent distincts grâce à des identifiants internes et des
dates de téléchargement (le navigateur peut ajouter un suffixe de doublon).
Les anciens titres de conversation sont recalculés à partir des échanges
utilisateurs anonymisés déjà enregistrés.

En cliquant sur « Télécharger le PDF » avec un compte, une copie exacte
du contenu généré est également conservée dans le stockage local de MedAI.
La copie est consultable via le nom du fichier ou l'icône œil, et peut être
retéléchargée même après la fermeture de la session ou une reconnexion.
Une copie chiffrée AES-256-GCM est stockée dans `medai_saved_reports`,
séparément des anciens événements `medai_report_downloads`. La clé est
créée dans le volume Docker privé `report_keys` (fichier avec permissions
restreintes, non versionné). Les noms et dates nécessaires à l'historique
restent des métadonnées SQL, protégées par l'authentification. Sauvegarder
le volume de clé et la base de données ensemble : perdre la clé rend les
copies illisibles. L'API vérifie le propriétaire avant toute lecture ou
suppression, utilise une réponse sans cache et ne contacte aucun service
externe. Ce mécanisme ne constitue pas une certification de sécurité ou
de conformité médicale.

En mode invité, les PDF sont uniquement en mémoire dans l'onglet, jusqu'au
rechargement ou à la connexion. Les anciens PDF (3.3.1 et avant) n'ont
jamais été stockés dans la base : ceux de la liste sont signalés comme
anciens, non consultables dans l'application ; les fichiers locaux restent
inchangés. La suppression d'une entrée efface la copie serveur, pas les
fichiers précédemment téléchargés. Si l'archivage échoue, le PDF peut
toujours être téléchargé directement depuis la session. Le journal de
téléchargements est indépendant de l'historique des conversations.

## Mise à jour Windows

Démarrer Docker Desktop puis, depuis le dépôt :

```powershell
git switch agentAi
git pull origin agentAi
powershell -ExecutionPolicy Bypass -File .\scripts\update-medai-chat.ps1
```

La mise à jour reconstruit API et frontend, vérifie les comptes, le NLP,
le dialogue de détresse et le PDF sur des données fictives, sans supprimer
les volumes ni recalculer les embeddings. La première reconstruction
installe les dépendances PDF et les polices dans l'image de l'API.

Les tests automatisés couvrent notamment les parcours self/other/unknown,
la confirmation vocale, l'impossibilité de transmettre les observations
d'une autre personne, l'accès au PDF et le rendu multilingue. Ils ne
constituent pas une validation clinique.
