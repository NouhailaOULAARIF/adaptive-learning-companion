"""
settings.py — Configuration par variables d'environnement.

Principe : le code lit sa configuration depuis l'environnement (ou un fichier
.env en local). Aucune clé secrète n'est écrite en dur, donc rien de sensible
n'est poussé sur GitHub. On copie simplement `.env.example` vers `.env` et on
remplit ses valeurs.

Chaque intégration "réelle" (Neo4j, LLM) est ACTIVÉE si sa configuration est
présente, sinon le service bascule automatiquement sur un repli local. C'est ce
qui permet au projet de tourner partout : avec de vrais services quand ils sont
configurés, en mode autonome sinon.
"""

import os
from pathlib import Path

# Charge un fichier .env s'il existe (python-dotenv). Optionnel : si le paquet
# n'est pas installé, on continue avec les variables d'environnement système.
try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parent / ".env")
except Exception:
    pass


def _bool(nom, defaut=False):
    return os.getenv(nom, str(defaut)).lower() in {"1", "true", "yes", "oui"}


# ------------------------------------------------------------------ Neo4j
NEO4J_URI = os.getenv("NEO4J_URI", "")            # ex: bolt://localhost:7687
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "")
# Neo4j est "activé" seulement si une URI est fournie.
NEO4J_ACTIVE = bool(NEO4J_URI)

# ------------------------------------------------------------------ LLM
# Fournisseur : "groq" (gratuit, compatible OpenAI) ou "gemini" (Google, gratuit).
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "groq").lower()
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_MODEL = os.getenv("LLM_MODEL", "")  # valeur par défaut choisie dans llm.py
# Le vrai LLM est "activé" seulement si une clé est fournie.
LLM_ACTIVE = bool(LLM_API_KEY)

# Embeddings pour la récupération RAG : "tfidf" (local, aucune clé) ou "gemini".
EMBEDDINGS = os.getenv("EMBEDDINGS", "tfidf").lower()

# ------------------------------------------------------------------ Sécurité API
# Clé d'API que la plateforme cliente doit envoyer dans l'en-tête X-API-Key.
# Si vide, l'authentification est désactivée (pratique en développement).
API_KEY = os.getenv("API_KEY", "")
API_AUTH_ACTIVE = bool(API_KEY)

# Origines autorisées pour CORS (front séparé). "*" par défaut en dev.
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "*").split(",")

# URL appelée pour notifier la plateforme cliente d'un événement (webhook sortant).
# Optionnel : laissé vide, aucun webhook n'est émis.
WEBHOOK_URL = os.getenv("WEBHOOK_URL", "")


def resume():
    """Petit récapitulatif de l'état des intégrations (affiché au démarrage)."""
    return {
        "neo4j": "actif" if NEO4J_ACTIVE else "repli networkx",
        "llm": f"{LLM_PROVIDER} actif" if LLM_ACTIVE else "repli template",
        "embeddings": EMBEDDINGS,
        "auth_api": "activée" if API_AUTH_ACTIVE else "désactivée",
    }
