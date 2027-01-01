# Dossier de validation à remettre au professionnel habilité

Ce lot ne contient **aucun protocole cliniquement approuvé**. Les dossiers
de relecture déjà exportés depuis la base documentaire locale se trouvent
dans `data/knowledge/review/` (non versionné ; ils correspondent aux PDF
présents sur le poste). Les six fichiers de `brouillons/` ne sont pas
exécutables.

## Six fiches attendues

Les pages ci-dessous sont des repères **physiques** dans le PDF officiel
IFRC 2025 de 594 pages, et non une liste de gestes ni une autorisation
de les appliquer. Le catalogue de relecture inclut également les candidats
ERC et CICR, en séparant les publics.

| Dossier | Chapitre IFRC à relire | Fichier de revue |
| --- | --- | --- |
| Arrêt cardiaque | 159–185 | arret_cardiaque.json |
| Étouffement | 238–244 | etouffement.json |
| Hémorragie | 256–266 | hemorragie.json |
| Brûlure | 288–298 | brulure.json |
| Inconscience | 152–158 | inconscience.json |
| AVC | 366–375 | avc.json |

## Grille à remplir pour chaque fiche et groupe de victime

- [ ] Identifier le validateur habilité, le public et le groupe de victime.
- [ ] Vérifier l'édition, les références précises, le contexte, les droits
  de réutilisation et l'adaptation au Maroc.
- [ ] Définir les critères d'entrée, les limites et les cas d'exclusion.
- [ ] Écrire le graphe des étapes, des choix et des transitions, y compris
  l'arrêt du guidage lorsque les observations changent.
- [ ] Rédiger une seule consigne courte par étape et langue.
- [ ] Relire indépendamment le français, l'arabe et la darija.
- [ ] Relier chaque étape aux références documentaires exactes :
  `chunk_id`, `source_sha256`, `page`.
- [ ] Vérifier les audios facultatifs, leurs empreintes et leur langue.
- [ ] Tester les parcours, les réponses ambiguës, la fiche absente,
  les changements d'observations et les erreurs techniques.
- [ ] Renseigner la version, les dates de revue et de validité, puis
  signer **uniquement après** la validation humaine réelle.

Le schéma de la fiche signée est disponible sans réindexation :

```powershell
docker compose --profile rag run --rm knowledge protocol-schema
```

La procédure de signature et de publication figure dans
[AGENT_MEDAI.md](../../AGENT_MEDAI.md). Les clés de test ne doivent
jamais être utilisées pour signer des fiches réelles. Une fois une fiche
réellement approuvée et signée, le registre contrôle sa signature,
son empreinte, sa version, son groupe, sa langue, ses conditions et
ses références avant affichage. Ne pas remplir artificiellement la
collection clinique pour la démonstration.

Pendant l'attente de la validation, l'interface peut démontrer la
classification, la collecte déclarative conversationnelle, le bilan
et le mode compte/historique sans produire de gestes médicaux.

Mise à jour 3.1 : les six brouillons contiennent des **blocs de relecture**
sourcés (champ `review_candidate`), dont un premier rattachement aux chunks
ERC vérifiables. Les étapes exécutables restent volontairement vides.
Voir [GUIDAGE_A_VALIDER.md](../../GUIDAGE_A_VALIDER.md) pour la progression
vers le guidage véritable.

Les dossiers de revue lisibles et les gabarits à compléter sont également
versionnés dans [relecture/](relecture/README.md). Actualiser les références
avec la commande `review-pack` ; vérifier les fiches signées avec
`preflight-protocol` et la couverture avec `protocol-readiness`.
