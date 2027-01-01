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
