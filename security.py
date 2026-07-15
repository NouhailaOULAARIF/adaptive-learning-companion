"""
security.py — Authentification simple par clé d'API.

Pour qu'une plateforme éducative externe puisse consommer ce microservice en
toute sécurité, on protège les routes par une clé transmise dans l'en-tête
`X-API-Key`. La plateforme cliente conserve cette clé secrète et l'envoie à
chaque appel.

Si `API_KEY` n'est pas configurée (développement local), l'authentification est
désactivée : pratique pour tester, tout en restant fermée en production.
"""

from fastapi import Header, HTTPException, status

import settings


def verifier_cle(x_api_key: str = Header(default="")):
    """Dépendance FastAPI : bloque l'appel si la clé est absente/incorrecte."""
    if not settings.API_AUTH_ACTIVE:
        return  # auth désactivée en dev
    if x_api_key != settings.API_KEY:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Clé d'API manquante ou invalide (en-tête X-API-Key).",
        )
