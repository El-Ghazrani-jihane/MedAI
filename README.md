# First Aid AI Assistant

## Description
Développement d'un chatbot agentique de TALN dédié aux premiers secours et à l'assistance pré-hospitalière.

Le système repose sur une architecture déterministe et sécurisée (Guardrails), où le LLM assure uniquement la compréhension du langage naturel, tandis que les consignes médicales proviennent exclusivement d'une base de protocoles validés (Croix-Rouge, Croissant-Rouge, ERC), sans génération médicale libre.

## Fonctionnalités
- Détection et classification des situations d'urgence.
- Assistance guidée étape par étape selon des protocoles validés.
- Interface vocale et multilingue (Français, Arabe, Darija).
- Géolocalisation pour faciliter l'intervention des secours.
- Génération d'un bilan secouriste pour la transmission aux équipes médicales.

## Stack technique
- **Backend :** Python, FastAPI, LangGraph.
- **IA / NLP :** LLM, RAG, Whisper, Ollama.
- **Vector Database :** Qdrant.
- **Sécurité :** Guardrails, Pydantic, Presidio.
- **Déploiement :** Docker, Docker Compose, Caddy.

## Équipe du projet
- Tasnim Chaoui
- Jihane El Ghazrani

## Sprint 2 — Qdrant
Voir [QDRANT_SPRINT2.md](QDRANT_SPRINT2.md) pour la procédure locale d’ingestion et de recherche hybride.

## Agent LangGraph — prototype académique

Voir [AGENT_MEDAI.md](AGENT_MEDAI.md) pour les commandes de démarrage, l'architecture, les tests, l'intégration Qdrant/Ollama, le mode dégradé et la procédure de revue par expert. **Le projet ne contient aucune fiche clinique approuvée et n'est pas destiné à un usage réel en situation d'urgence.**
