"""
services/webhooks.py — Notification sortante vers la plateforme cliente.

Quand un événement pédagogique se produit (ex : le niveau de l'apprenant a été
adapté), on peut prévenir la plateforme cliente en appelant l'URL de webhook
qu'elle a configurée. C'est le mécanisme standard d'intégration "push" : au lieu
que la plateforme nous interroge en boucle, c'est nous qui la notifions.

Sans `WEBHOOK_URL` configurée, la fonction ne fait rien (aucune erreur).
"""

import httpx

import settings


def notifier(evenement: str, donnees: dict) -> bool:
    """Envoie {evenement, donnees} à l'URL de webhook. Renvoie True si émis."""
    if not settings.WEBHOOK_URL:
        return False
    try:
        httpx.post(
            settings.WEBHOOK_URL,
            json={"evenement": evenement, "donnees": donnees},
            timeout=5,
        )
        return True
    except httpx.HTTPError:
        return False  # on n'interrompt jamais l'utilisateur pour un webhook
