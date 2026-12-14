
# Image Python de base
FROM python:3.12-slim

# Dossier de travail dans le conteneur
WORKDIR /app

# Installer les dépendances
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copier le code du backend
COPY app/ ./app/

# Port utilisé par FastAPI
EXPOSE 8000

# Démarrer le serveur FastAPI
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
