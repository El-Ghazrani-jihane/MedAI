# MedAI 3.3 — Dialogue et bilan de transmission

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
la révision courante ; la réponse interdit la mise en cache. Le PDF n'est pas
archivé par le serveur : seul l'utilisateur choisit où le sauvegarder et
avec qui le partager. Télécharger avant de terminer la session.
Les données de santé et de localisation doivent rester confidentielles.

## Historique des bilans (3.3.1)

L'icône de document avec horloge dans la barre supérieure ouvre la liste des
téléchargements, sans fermer la conversation active ni la sidebar. Chaque
export a un nom de fichier unique, daté en UTC ; la liste affiche la date et
l'heure locales de la demande de téléchargement. Un navigateur ne permet pas
de vérifier si l'utilisateur a effectivement conservé le fichier sur disque.

Avec un compte, seuls le nom et la date sont enregistrés dans PostgreSQL
(table `medai_report_downloads`, créée automatiquement). Cette liste est
indépendante de l'historique des conversations et peut être supprimée entrée
par entrée. En mode invité, elle est temporaire, limitée à l'onglet jusqu'au
rechargement ou à la connexion. Les anciens PDF téléchargés avant cette
version ne peuvent pas être recensés automatiquement.

Le PDF lui-même reste dans le dossier de téléchargements de l'appareil.
Il n'est jamais stocké dans le journal, et la suppression d'une entrée
n'efface pas le fichier local. Le journal ne permet pas de récupérer un PDF
qui a été effacé du disque. Aucun nom de patient, contenu clinique, GPS ou
identifiant de session n'y est enregistré. Si la base de données est
indisponible, le téléchargement reste possible et l'interface signale que
l'entrée n'a pas pu être enregistrée.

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
