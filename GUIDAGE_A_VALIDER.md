# MedAI 3.1 — de la compréhension au véritable guidage

## Objectif

Le produit cible est un assistant préhospitalier qui aide un témoin à
contacter les secours, comprendre quelle situation est rapportée, retrouver
une fiche **approuvée et applicable**, et restituer une seule consigne courte
à la fois. Le LLM ne rédige jamais le soin. Le bilan est le rapport transmis,
pas la finalité du projet.

## Pourquoi le prototype ne donnait pas de consignes

Deux problèmes distincts :
1. L'intention imprécise (par exemple « une personne est en train de mourir »)
   ne correspondait pas forcément aux six classes et Qwen pouvait dépasser
   son budget. La branche de détresse locale évite ce blocage : appel,
   question conscience puis respiration, triage contextualisé, bilan.
   Une intention imprécise ne devient pas un diagnostic.
2. La collection documentaire contient des extraits, mais la collection
   de protocoles approuvés n'est pas alimentée par un clinicien.
   Il n'est donc pas légitime de convertir n'importe quel extrait en
   instruction opérationnelle automatique.

## Dossier de relecture tangible

Les six JSON dans `data/fiches/brouillons/` ont maintenant des blocs de
relecture structurés, leurs pages et les questions de validation. Les
candidats ERC pour l'arrêt cardiaque et l'étouffement incorporent aussi les
identifiants exacts de certains chunks extraits localement. Les références
IFRC sont des repères de pages de la publication officielle ; les identifiants
Qdrant doivent être rattachés au fichier local vérifié. Cette copie IFRC
d'origine présente des erreurs de décompression dans l'environnement de
développement : aucun identifiant IFRC n'a été inventé.

Sources principales :
- ERC, *Guidelines 2025 on Resuscitation for Everyone*, PDF p. 22–28 et
  58–59, correspondant aux documents du projet.
  https://www.erc.edu/media/p5ymaeej/gl2025_layperson_book_ipdf-v11-e.pdf
- ERC, *Adult Basic Life Support* (2025), p. 11 : priorité appel, haut-parleur,
  observation de la respiration et aide du régulateur en cas de doute.
  https://www.erc.edu/media/wrhj5sye/gl2025-04-bls-e.pdf#page=11
- IFRC, *International First Aid, Resuscitation and Education Guidelines
  2025*, sections indiquées dans chaque brouillon.
  https://www.ifrc.org/sites/default/files/2026-03/IFRC%20International%20First%20Aid%2C%20Resuscitation%20and%20Education%20Guidelines%202025.pdf

Ces blocs ne sont pas des fiches cliniques terminées, ne sont pas exposés
dans le chat et n'ont pas été signés. Ils accélèrent la rédaction des
véritables fiches avec le professionnel habilité.

## Passage à une fiche opérationnelle

1. Vérifier chaque source, image et page ; associer les références réelles
   (ID, SHA, page) à chaque étape en consultant le catalogue Qdrant.
2. Le professionnel rédige, adapte et approuve les critères, les phrases,
   les transitions et les audios. Valider FR/AR/darija individuellement.
3. Construire et signer la fiche selon `AGENT_MEDAI.md`, puis publier
   dans `medai_protocols_v1` via la commande documentée. Ne jamais
   signer avec une clé de test ou changer manuellement le statut.
4. L'agent vérifie les conditions, la provenance et la signature. La fiche
   disponible peut être démarrée à l'écrit ou à la voix. Les choix exacts
   de la fiche sont reconnus ; le choix vocal est confirmé avant transition.
   Une nouvelle observation non comprise arrête le guidage. Les consignes
   affichent la fiche, sa version, son étape et les pages sources.
5. Conduire les tests sur simulateur, les cas ambigus, les erreurs de
   transcription et les essais supervisés. La qualité des voix cliniques
   et la validation locale restent à prouver.

## Version 3.1

- Dialogue de détresse en français, arabe et darija sans attendre Ollama.
  Une réponse inconnue mène à une relance ciblée, puis à un champ laissé
  inconnu plutôt qu'une boucle et une déduction dangereuse.
- Sidebar : nouvelle conversation, historique consultable, compte,
  déconnexion explicite. Les conversations ouvertes en mode connecté
  sont automatiquement archivées par défaut ; le réglage Confidentialité
  contrôle les prochaines conversations, et le mode invité ne conserve
  rien. Avis visible avant inscription/connexion. Déconnexion : le compte
  est révoqué et l'archivage cesse ; la session de secours continue.
- Les 35 tests API ont réussi (1 test du décodeur ASR ignoré, dépendance
  facultative absente). Les tests de signature utilisent exclusivement
  des étapes fictives. Le bundle React a été testé en DOM avec une API
  locale : inscription sans cookie, phrase de détresse, progression,
  historique automatique, déconnexion en cours de chat, dialogue invité,
  lecture de l'archive après reconnexion. Aucun test clinique réel.
- Relancer `scripts/update-medai-chat.ps1` après récupération de la branche
  agentAi : nouvelle sonde de détresse, sans recalcul de Qdrant ni
  téléchargement de poids. La sonde Windows reste à exécuter sur
  l'installation réelle.

## Dossiers de validation et contrôle de disponibilité

Les six dossiers lisibles à remettre au professionnel sont disponibles dans
[`data/fiches/relecture/`](data/fiches/relecture/README.md). Leurs repères
sont issus des brouillons et de l'extraction historique vérifiée de 472
chunks ; ils ne prouvent ni la validité clinique ni l'état actuel du Qdrant
du poste Windows.

Une fois Docker démarré :

```powershell
docker compose --profile rag build knowledge
docker compose --profile rag run --rm knowledge review-pack
docker compose --profile rag run --rm knowledge protocol-readiness
```

`review-pack` génère les dossiers et gabarits de revue avec les références
du Qdrant local, sans calcul d'embeddings. Les brouillons restent non
exécutables et le programme n'écrase pas les annotations existantes.

`protocol-readiness` distingue les fiches absentes, signatures/références
non vérifiables, index ambigus et sélections techniquement vérifiées. La
matrice couvre six scénarios, deux publics (témoin et auto-secours), trois
groupes d'âge et trois langues (36 combinaisons, 108 avec les langues).
Une sélection vérifiée ne signifie pas que le cas concret est applicable
ou que le contenu est cliniquement certifié.

Quand le professionnel a effectivement complété, validé puis signé une
fiche conformément à AGENT_MEDAI.md, vérifier son fichier canonique avant
publication (remplacer le nom par celui de la fiche) :

```powershell
docker compose --profile rag run --rm knowledge preflight-protocol /data/fiches/approuvees/fiche__v1.json
docker compose --profile rag run --rm knowledge publish-protocol /data/fiches/approuvees/fiche__v1.json
docker compose --profile rag run --rm knowledge protocol-readiness
```

La prévalidation est en lecture seule. Les clés et les fiches approuvées
restent locales ; aucune signature n'est créée automatiquement. Ne jamais
faire passer une fiche de test pour une fiche médicale.

## Rédaction assistée hors ligne

Le script `scripts/prepare-clinical-review.ps1` ouvre l'atelier local :
les extraits documentaires sont exportés avec leurs références, et
le professionnel rédige les étapes multilingues et leurs transitions.
Les fichiers exportés sont des brouillons non exécutables ; `check-draft`
contrôle leur structure et les références présentes dans Qdrant.
L'atelier ne comporte aucun bouton d'approbation ou de publication.
Voir [le guide de relecture](data/fiches/relecture/README.md).
