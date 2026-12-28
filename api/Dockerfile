
# Image Python de base
FROM python:3.12-slim

# Dossier de travail dans le conteneur
WORKDIR /app

# TTS local : aucune API cloud ni poids supplémentaires.
RUN apt-get update && apt-get install -y --no-install-recommends espeak-ng fonts-dejavu-core && rm -rf /var/lib/apt/lists/*

# Installer les dépendances
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copier le code du backend
COPY requirements-asr.txt .
ARG WITH_ASR=0
RUN if [ "$WITH_ASR" = "1" ]; then pip install --no-cache-dir -r requirements-asr.txt; fi
COPY app/ ./app/
COPY tests_agent/ ./tests_agent/
ENV PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 LANGSMITH_TRACING=false LANGCHAIN_TRACING_V2=false

# Refuser une image ASR dont le vrai décodeur ne sait pas lire un WAV.
# Sonde sans modèle et sans accès réseau : aucun téléchargement des poids.
RUN if [ "$WITH_ASR" = "1" ]; then python -m app.diagnostics check-audio-decoder; fi

# Port utilisé par FastAPI
EXPOSE 8000

# Démarrer le serveur FastAPI
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
