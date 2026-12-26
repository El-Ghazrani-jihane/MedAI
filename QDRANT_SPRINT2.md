# MedAI — Sprint 2 : ingestion et recherche Qdrant

## Objectif

Alimenter une base **documentaire** à partir des trois PDF existants dans `docs/`,
puis préparer le futur RAG strict. Rien n'est considéré comme un protocole
médical validé sur la seule base d'une extraction automatique.

- `medai_knowledge_v1` : passages non validés, recherche documentaire et préparation des fiches.
- `medai_protocols_v1` : index réservé aux fiches validées par un expert. Vide au départ.
  LangGraph devra vérifier la fiche canonique et sa version, puis exécuter des étapes fixes.
  La similarité vectorielle ne suffit jamais à choisir un geste clinique.

## Mise à jour d'une base déjà indexée

Depuis le dossier MedAI, sur la branche `feature/qdrant`, avec le modèle déjà
téléchargé et les volumes Docker existants :

```powershell
git switch feature/qdrant
git pull origin feature/qdrant
docker compose --profile rag build knowledge
docker compose --profile rag run --rm knowledge enrich
docker compose --profile rag run --rm knowledge review
docker compose --profile rag run --rm knowledge status
docker compose --profile rag run --rm knowledge search "Comment reconnaître un arrêt cardiaque chez un adulte ?" --issuer ERC --scenario arret_cardiaque --focus reconnaissance --limit 3
```

`enrich` ajoute des métadonnées aux points existants, sans recalcul des
embeddings et sans supprimer de points. Garder les volumes Docker ; ne pas
utiliser `docker compose down -v`. Dans le corpus initial de démonstration
(98 chunks ERC + 374 CICR), le nombre de points doit rester 472.

Le catalogue documentaire classe des pages candidates par scénario, public,
contexte et objectif de recherche, sur la base de l'empreinte SHA-256 exacte
du PDF. La recherche ciblée exige ces métadonnées ; le public par défaut
est `grand_public`. Pour la reconnaissance de l'arrêt cardiaque dans l'ERC,
la page PDF 23 est sélectionnée ; l'introduction, le don d'organes et les
soins avancés ne sont pas candidats à ce filtre. Les pages du CICR relatives
aux conflits armés sont séparées (`--review-audience secouristes_formes`).
Sans candidat correspondant, la recherche s'arrête sans repli. Sans
`--scenario`, la recherche reste documentaire générale.

`review` écrit les six dossiers de relecture dans
`data/knowledge/review/` à partir des brouillons versionnés dans
`data/fiches/brouillons/`. Chaque dossier contient les références aux chunks,
pages et empreintes, avec les candidats grand public séparés des références
contextuelles. Une page candidate n'est pas un passage cliniquement validé.
Les étapes restent vides et l'approbation nulle. Brûlure et AVC nécessitent
encore une adaptation grand public validée ; les autres dossiers doivent aussi
être complétés et validés. Aucun point clinique n'est ajouté à
`medai_protocols_v1`.

## Intégrer la troisième source : IFRC 2025

La copie initiale a des erreurs binaires de décodage et reste bloquée.
L'édition officielle anglaise comporte 594 pages PDF. Le script PowerShell
télécharge uniquement le PDF officiel sur le poste, puis demande au service
knowledge de vérifier la pagination, les six repères et le décodage du texte
hors ligne avant de remplacer le fichier dans `docs/`. Une copie de l'ancien
fichier est sauvegardée dans `data/knowledge/` (ignoré par Git).
Aucune donnée de santé ni aucun secret n'est envoyé.

Source officielle :
https://www.ifrc.org/document/ifrc-international-first-aid-resuscitation-and-education-guidelines-2025

Depuis la racine de MedAI, après `git pull` sur la branche et reconstruction :

```powershell
docker compose --profile rag build knowledge
.\scripts\prepare-ifrc.ps1
docker compose --profile rag run --rm knowledge extract
docker compose --profile rag run --rm knowledge index
docker compose --profile rag run --rm knowledge review
docker compose --profile rag run --rm knowledge audit
```

Si l'exécution des scripts PowerShell est bloquée, télécharger le fichier
anglais via la page officielle et le placer manuellement dans `docs/` sous
le nom exact `IFRC International First Aid, Resuscitation and Education Guidelines 2025.pdf`,
après sauvegarde de l'ancien fichier. Vérifier avant extraction :

```powershell
docker compose --profile rag run --rm --no-deps knowledge verify-ifrc
```

La vérification contrôle la structure, les erreurs de lecture et la
correspondance avec l'empreinte SHA-256 de l'édition anglaise officielle
téléchargée et vérifiée le 26 décembre 2026 :
`eed67bdff38ca8a7628c7b01be5bcd23796601e0d85bb021dc301ec3f9ff8f1f`.
Ce n'est pas une signature de l'éditeur. Une édition différente exige une
nouvelle relecture ; le manifeste conserve aussi l'empreinte du fichier. Il
n'est pas nécessaire de redéployer le modèle ni de supprimer les volumes.
L'extraction traite les trois PDF, mais `index` ne recalcule que les chunks
manquants ou incompatibles. L'IFRC contient de nombreuses pages ; la nouvelle
indexation CPU peut être longue. Si interrompue, la même commande reprend
les points manquants.

Le catalogue `s2-review-3` utilise les pages physiques vérifiées sur le PDF
officiel de 594 pages. Le sommaire indique 158 pour l'arrêt cardiaque
adolescent/adulte, mais le titre commence réellement en page 159 :

| Scénario | Pages PDF IFRC |
| --- | --- |
| Inconscience | 152–158 |
| Arrêt cardiaque (adolescent/adulte) | 159–185 |
| Étouffement | 238–244 |
| Hémorragie | 256–266 |
| Brûlure | 288–298 |
| AVC | 366–375 |

L'IFRC vise les concepteurs de programmes et les formateurs. Ses chapitres
sont classés comme `referentiel`, et non comme consignes grand public.
Ils contiennent des contextes, variantes et données de recherche à relire.
Exemple de recherche documentaire ciblée pour préparer la fiche AVC :

```powershell
docker compose --profile rag run --rm knowledge search "AVC chez un adulte" --issuer IFRC --scenario avc --review-audience referentiel --limit 3
```

Les références IFRC sont séparées dans `evidence_reference_only` des
dossiers de relecture. Elles ne remplissent pas automatiquement les critères
de validation grand public et ne deviennent jamais des protocoles médicaux.

### Contrôler l'avancement sans embeddings

```powershell
docker compose --profile rag run --rm knowledge audit
```

Le rapport `data/knowledge/audit.json` indique l'état des extractions, les
points par source et empreinte, la présence des identifiants du manifeste
courant et la couverture documentaire des six scénarios par public.
`index_state: indexed` signifie que les IDs et métadonnées contrôlés sont
présents, pas que le corpus est médicalement valide. Examiner aussi
`manifest_complete`. Aucun LLM ou modèle d'embedding n'est chargé pour
cette commande. Les brouillons et rapports restent non cliniques.

Ne pas ajouter les PDF téléchargés ni leurs copies/extractions à un commit
sans vérifier les droits ; la publication IFRC autorise la copie non
commerciale avec attribution (p. 2 de l'édition officielle).

## Architecture

```text
docs/*.pdf (monté en lecture seule)
     | extraction PyMuPDF, qualité, tableaux et rendus de pages
     v
data/knowledge/{manifest.json,chunks.jsonl,pages/...}
     | BGE-M3 local : embeddings 1024 dimensions + sparse lexical
     v
Qdrant : dense (cosine) + sparse, fusion RRF
     | recherche de passages (revue documentaire seulement)
     v
Fiches élaborées, vérifiées et validées par expert — étape ultérieure
     | index séparé des identifiants, public, scénario, version
     v
LangGraph (non implémenté dans ce lot)
```

Le profil Docker `rag` ajoute deux services ponctuels :

- `knowledge-model` télécharge uniquement les fichiers du modèle BAAI/bge-m3
  vers le volume Docker `bge_model`. Aucun PDF ni fichier .env n'y est monté.
- `knowledge` extrait, indexe et recherche sur un réseau Docker interne,
  avec le modèle monté en lecture seule et Hugging Face en mode offline.
  Le modèle BGE-M3 est exécuté par FlagEmbedding, pas par un service cloud.
  L'usage de FlagEmbedding donne accès aux sorties dense et sparse du même modèle ;
  Ollama reste destiné au futur LLM de compréhension du langage.

Le service Qdrant existant garde son volume persistant `qdrant_data`.
Son port 6333 est lié à 127.0.0.1 pour le dashboard de développement.
FastAPI y accède par http://qdrant:6333. Aucun protocole ni texte médical
non validé n'est exposé par une route de chat.
L'isolation complète des autres services (proxy, accès, TLS) reste
à terminer avant tout déploiement réel.

## Étapes d'exécution (PowerShell, depuis MedAI)

Garder le fichier .env local existant. Ne pas l'écraser avec .env.example.
Vérifier que les PDF sont bien dans docs/. Le premier build et le
téléchargement du modèle nécessitent une connexion Internet et plusieurs Go
de disque. L'inférence et l'indexation suivantes se font localement.

```powershell
docker compose up -d qdrant
docker compose --profile rag build knowledge
docker compose --profile rag run --rm knowledge init
```

Ouvrir http://localhost:6333/dashboard et vérifier les deux collections
(éventuellement encore vides). Le nom historique QDRANT_COLLECTION est conservé
pour compatibilité ; les deux nouveaux noms sont configurables dans .env.example.

### 1. Extraire et vérifier les documents

```powershell
docker compose --profile rag run --rm knowledge extract
```

Ouvrir `data/knowledge/manifest.json` pour voir l'état de chaque source,
les erreurs, les pages sans texte et les pages nécessitant une revue.
Le pipeline utilise les paragraphes/blocs du PDF et le sommaire lorsque
disponible, sans joindre deux pages. Les passages très longs sont divisés
sur des frontières de mots. Chaque tableau détecté dispose de ses cellules
dans le payload, ainsi qu'une représentation textuelle.

Une image PNG de la page entière relie les chunks à la mise en page,
aux photos, dessins vectoriels et schémas. Le modèle BGE-M3 ne comprend
pas l'image elle-même : ne pas confondre conservation visuelle et
interprétation des figures. Les figures exigent une revue et une description
validée, tout comme les tableaux complexes et l'ordre des colonnes.
Le texte des images non transcrit reste à traiter. Pour tenter un OCR des
pages sans texte détecté, dans Docker :

```powershell
docker compose --profile rag run --rm knowledge extract --ocr
```

### 2. Télécharger une fois le modèle local

```powershell
docker compose --profile rag run --rm --no-deps knowledge-model download-model
```

### 3. Indexer et tester

```powershell
docker compose --profile rag run --rm knowledge index
docker compose --profile rag run --rm knowledge status
docker compose --profile rag run --rm knowledge search "arrêt cardiaque"
docker compose --profile rag run --rm knowledge search "توقف القلب"
docker compose --profile rag run --rm knowledge search "hemorragie" --issuer CICR
```

Une commande search affiche des extraits et leurs références, pas des consignes
à suivre. Les scores RRF ne représentent pas une probabilité de validité.
La collection documentaire garde la trace des versions par empreinte SHA-256.
Une répétition de l'indexation vérifie les IDs, les métadonnées et les vecteurs
des points existants, puis ne vectorise que les points manquants. Les points
incompatibles sont signalés ; les anciennes versions ne sont pas supprimées
automatiquement.
En cas d'échec interrompant index, relancer la même commande après correction.

**Si une source est illisible**, l'extraction normale échoue et index refuse
le corpus incomplet. Corriger ou remplacer le PDF à partir d'une source autorisée.
Pour une démonstration documentaire locale uniquement, une indexation partielle
doit être explicitement demandée à chaque étape :

```powershell
docker compose --profile rag run --rm knowledge extract --allow-partial
docker compose --profile rag run --rm knowledge index --allow-partial
```

Ne jamais publier ni déployer cette indexation partielle comme un corpus clinique.

### 4. Vérifier FastAPI et les tests

```powershell
docker compose up -d --build api
docker compose --profile rag run --rm --no-deps --entrypoint python knowledge -m unittest discover -s tests -v
```

http://localhost:8000/health/qdrant indique si la connexion fonctionne et les
collections sont présentes. Cet endpoint ne valide ni la couverture du corpus
ni les protocoles.

Les tests couvrent l'extraction d'un PDF synthétique, les IDs reproductibles,
le blocage d'un corpus incomplet, la fusion hybride sur Qdrant en mémoire
avec embeddings synthétiques, les filtres et l'isolation des fiches validées,
l'enrichissement sans modification des vecteurs, la reprise de l'indexation,
l'identification structurelle IFRC sur un PDF synthétique, l'audit des IDs
et l'export de dossiers de relecture non cliniques.
Ils ne remplacent pas les tests avec le véritable modèle, les six scénarios,
les langues, les requêtes ambiguës et l'expertise secouriste.

## Métadonnées et sécurité médicale

Chaque chunk est associé à sa source, son édition, son empreinte SHA-256,
sa page PDF (numérotation à partir de 1), son public, sa langue, sa section,
son type, le chemin relatif du rendu de sa page et son statut `unreviewed`.
La valeur `clinical_use: false` est obligatoire pour le corpus documentaire.

Ne pas transformer les résultats Qdrant en consignes via un LLM.
Une fiche validée devra contenir des étapes, conditions, transitions,
sources précises, version, identité du validateur et empreinte d'intégrité.
Les descriptions d'illustrations et les traductions devront également être
validées. Vérifier les droits de stockage/réutilisation des référentiels
avant tout partage ou déploiement. Les données produites sont ignorées par Git.

Attention : le fichier .env semble déjà suivi dans l'historique du dépôt.
Le nouveau .gitignore exclut les futurs fichiers .env non suivis, mais
ne retire pas un fichier déjà suivi. Ne jamais publier de secrets.
Prévoir la rotation des identifiants exposés et, après avoir sauvegardé
le .env local, la désindexation Git et le nettoyage d'historique séparément.

## Références techniques

- Qdrant : https://qdrant.tech/documentation/search/hybrid-queries/
- BGE-M3 : https://huggingface.co/BAAI/bge-m3
- PyMuPDF : https://pymupdf.readthedocs.io/
