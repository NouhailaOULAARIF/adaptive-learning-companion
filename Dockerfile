# Dockerfile — image de l'API FastAPI
FROM python:3.11-slim

WORKDIR /app

# Dépendances d'abord (meilleur cache Docker)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Code
COPY . .

EXPOSE 8000

# Démarre l'API. --host 0.0.0.0 pour être joignable depuis l'extérieur du conteneur.
CMD ["uvicorn", "api:app", "--host", "0.0.0.0", "--port", "8000"]
