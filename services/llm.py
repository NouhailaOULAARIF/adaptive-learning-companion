"""
services/llm.py — Client LLM unifié (Groq ou Gemini), avec repli.

Intention
---------
On veut appeler un VRAI grand modèle de langage pour générer les réponses du
companion. Deux fournisseurs gratuits sont supportés :
- Groq  : API compatible OpenAI, très rapide (modèles Llama).
- Gemini: API Google Generative Language.

On expose une seule fonction `generer(system, user)` qui masque les différences
entre fournisseurs. Si aucune clé n'est configurée, `LLM_ACTIVE` est faux et on
ne tente pas d'appel : l'appelant utilisera son repli. On n'utilise que `httpx`
(déjà présent) pour éviter d'ajouter des SDK lourds.
"""

import httpx

import settings

# Modèles par défaut si l'utilisateur n'en précise pas
DEFAUT_MODELE = {
    "groq": "llama-3.1-8b-instant",
    "gemini": "gemini-1.5-flash",
}


class LLMIndisponible(Exception):
    """Levée quand le LLM est mal configuré ou injoignable."""


def disponible() -> bool:
    return settings.LLM_ACTIVE


def _modele() -> str:
    return settings.LLM_MODEL or DEFAUT_MODELE.get(settings.LLM_PROVIDER, "")


def _generer_groq(system: str, user: str, temperature: float) -> str:
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {"Authorization": f"Bearer {settings.LLM_API_KEY}"}
    payload = {
        "model": _modele(),
        "temperature": temperature,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    }
    r = httpx.post(url, headers=headers, json=payload, timeout=30)
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"].strip()


def _generer_gemini(system: str, user: str, temperature: float) -> str:
    modele = _modele()
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{modele}:generateContent?key={settings.LLM_API_KEY}"
    )
    payload = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": [{"text": user}]}],
        "generationConfig": {"temperature": temperature},
    }
    r = httpx.post(url, json=payload, timeout=30)
    r.raise_for_status()
    data = r.json()
    return data["candidates"][0]["content"]["parts"][0]["text"].strip()


def generer(system: str, user: str, temperature: float = 0.3) -> str:
    """Appelle le LLM configuré. Lève LLMIndisponible si non configuré/erreur."""
    if not settings.LLM_ACTIVE:
        raise LLMIndisponible("Aucune clé LLM configurée.")
    try:
        if settings.LLM_PROVIDER == "groq":
            return _generer_groq(system, user, temperature)
        if settings.LLM_PROVIDER == "gemini":
            return _generer_gemini(system, user, temperature)
        raise LLMIndisponible(f"Fournisseur inconnu : {settings.LLM_PROVIDER}")
    except httpx.HTTPError as e:
        raise LLMIndisponible(f"Erreur d'appel LLM : {e}") from e
