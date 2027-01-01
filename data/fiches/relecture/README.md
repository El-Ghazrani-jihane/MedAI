# Dossiers de revue clinique — MedAI

**Non exécutables, non approuvés, uniquement destinés à un professionnel habilité.**

Ces six dossiers sont préparés à partir des brouillons du projet et de l'extraction
historique des 472 chunks ERC/CICR. Ils distinguent les candidats grand public,
les référentiels à adapter et les documents contextuels. Le PDF IFRC n'était
pas exploitable dans cette extraction historique : les repères IFRC restent à
vérifier dans la copie officielle. Les données présentes sur le poste Windows
peuvent avoir évolué.

| Scénario | Dossier à relire | Gabarit JSON à compléter |
| --- | --- | --- |
| Arrêt cardiaque | [Revue](arret_cardiaque.md) | [Brouillon](arret_cardiaque.payload-draft.json) |
| Étouffement | [Revue](etouffement.md) | [Brouillon](etouffement.payload-draft.json) |
| Hémorragie externe | [Revue](hemorragie.md) | [Brouillon](hemorragie.payload-draft.json) |
| Brûlure | [Revue](brulure.md) | [Brouillon](brulure.payload-draft.json) |
| Inconscience | [Revue](inconscience.md) | [Brouillon](inconscience.payload-draft.json) |
| AVC | [Revue](avc.md) | [Brouillon](avc.payload-draft.json) |

Le gabarit est volontairement invalide comme protocole. Le validateur prépare
un fichier distinct après revue de l'applicabilité et du contenu. Ne rien signer
ni publier avant cette revue et les tests nécessaires.

## Actualiser les références sur le poste qui héberge Qdrant

Depuis la racine de MedAI (Docker Desktop démarré) :

```powershell
docker compose --profile rag build knowledge
docker compose --profile rag run --rm knowledge review-pack
docker compose --profile rag run --rm knowledge protocol-readiness
```

Ces commandes ne recalculent aucun embedding et n'ajoutent aucun point clinique.
Les résultats de revue actualisés se trouvent dans `data/knowledge/approval-review/`.
Les JSON de références dans `references/` sont régénérés ; les Markdown et
gabarits déjà existants sont conservés pour éviter d'écraser des annotations.
Pour une nouvelle copie de revue, utiliser un nouveau dossier sous le volume
`/data/knowledge`, par exemple :

```powershell
docker compose --profile rag run --rm knowledge --output /data/knowledge/revue_v2 review-pack
```

Voir [GUIDAGE_A_VALIDER.md](../../../GUIDAGE_A_VALIDER.md) pour le passage de la
revue à une publication vérifiée.

## Atelier de rédaction local

Sur le poste Windows, lancer depuis MedAI :

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\prepare-clinical-review.ps1
```

Le script reconstruit le worker knowledge (couches Docker existantes
réutilisées) et crée `data/knowledge/review-workspace/atelier.html`.
Il ouvre ce fichier dans le navigateur local. Aucun embedding n'est
recalculé, aucun appel au LLM, aucun envoi au cloud. L'atelier affiche
les extraits exacts de Qdrant, leur provenance et la catégorie de revue.
Les blocs de relecture et les formulations préliminaires déjà présentes
dans les brouillons sont préremplis, avec seulement leurs références
exactes retrouvées. Ce ne sont pas des séquences médicales : aucune
condition d'entrée ni transition n'est générée. Le professionnel peut
rédiger les étapes, leurs traductions, leurs choix et les transitions,
en associant leurs sources, puis exporter
un JSON par combinaison de scénario, public et groupe d'âge. Les
modifications ne sont pas persistées dans le navigateur : exporter
chaque brouillon avant fermeture ou changement de population.

Chaque fichier exporté reste au statut `draft`, `clinical_use: false`.
Pour relire une fiche existante, l'importer depuis l'atelier.
Les formulaires ne valident pas les gestes, l'applicabilité ou les
traductions. Les documents originaux et leurs images restent indispensables.
Les conditions d'entrée actuelles se limitent aux observations structurées
du moteur : si des critères supplémentaires sont nécessaires, ne pas
approuver la fiche avant adaptation de l'agent.

Copier le JSON exporté dans `data/knowledge/review-workspace/` puis,
par exemple, pour le brouillon d'arrêt cardiaque :

```powershell
docker compose --profile rag run --rm knowledge check-draft /data/knowledge/review-workspace/arret_cardiaque-review-draft.json
```

Cette vérification détecte les champs manquants, les transitions ou
langues incohérentes, les dates invalides et les références absentes
ou modifiées. Elle ne fait aucune publication et n'approuve rien.
Après relecture, tests et accord effectif du professionnel habilité,
suivre la procédure de signature indépendante dans AGENT_MEDAI.md.
