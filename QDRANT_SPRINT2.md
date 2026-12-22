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
encore une source grand public adaptée ; les autres dossiers doivent aussi
être complétés et validés. Aucun point clinique n'est ajouté à
`medai_protocols_v1`.

Le PDF IFRC initial est illisible. Remplacer localement le fichier par une
copie valide autorisée, portant le même nom dans `docs/`.
Source officielle :
https://www.ifrc.org/document/ifrc-international-first-aid-resuscitation-and-education-guidelines-2025

Puis relancer `extract` et `index` sans `--allow-partial`. Le pipeline
réutilise les embeddings des chunks identiques déjà indexés. La nouvelle
version IFRC devra encore être relue et ajoutée au catalogue avant d'être
accessible aux recherches ciblées.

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
l'enrichissement sans modification des vecteurs, la reprise de l'indexation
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
