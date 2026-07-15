"""
services/companion.py — RAG réel : récupération + génération par un vrai LLM.

Architecture RAG en deux temps :
1. RETRIEVAL : on cherche dans le corpus les passages les plus proches de la
   question (TF-IDF).
2. GENERATION : un vrai LLM (Groq/Gemini) rédige la réponse.
   - Si des passages pertinents existent, il s'appuie dessus (vrai RAG, sources
     renvoyées).
   - Sinon (salutation, question générale), il répond en tuteur avec ses
     connaissances, sans prétendre citer une source.

Repli : sans clé LLM, on utilise la génération par gabarit du module `rag`.
"""

from services import llm
from services.rag import COMPANION as RETRIEVER  # index TF-IDF réutilisé

# Consigne de style + d'ancrage donnée au LLM.
SYSTEM_PROMPT = (
    "Tu es un tuteur pédagogique pour une plateforme d'apprentissage. "
    "Réponds en français, directement et de façon concise (3 à 6 phrases). "
    "Ne commence PAS par 'Bonjour' et ne te présente pas à chaque message ; "
    "salue seulement si l'apprenant te salue. "
    "Si un CONTEXTE est fourni, appuie-toi dessus en priorité. "
    "Si tu ne sais pas, dis-le honnêtement plutôt que d'inventer."
)


def _prompt_avec_contexte(question, passages):
    contexte = "\n\n".join(
        f"[{i+1}] {p['titre']} : {p['texte']}" for i, p in enumerate(passages)
    )
    return (
        f"CONTEXTE :\n{contexte}\n\n"
        f"QUESTION : {question}\n\n"
        f"Réponds à la question en t'appuyant sur le contexte ci-dessus."
    )


def _prompt_general(question):
    return (
        f"Message de l'apprenant : {question}\n\n"
        f"Réponds brièvement en tuteur. Si c'est une salutation, salue en une "
        f"phrase et propose ton aide."
    )


def _provider():
    import settings
    return settings.LLM_PROVIDER


def repondre(question: str, k: int = 3) -> dict:
    """Répond via RAG si le sujet est couvert, sinon en tuteur général."""
    passages = RETRIEVER.recuperer(question, k=k)
    pertinents = bool(passages) and passages[0]["score"] > 0.0

    # 1) Génération par un vrai LLM si configuré.
    if llm.disponible():
        try:
            if pertinents:
                texte = llm.generer(SYSTEM_PROMPT, _prompt_avec_contexte(question, passages))
                return {"reponse": texte, "sources": passages, "moteur": f"llm:{_provider()}"}
            texte = llm.generer(SYSTEM_PROMPT, _prompt_general(question))
            return {"reponse": texte, "sources": [], "moteur": f"llm:{_provider()}"}
        except llm.LLMIndisponible:
            pass  # bascule sur le repli

    # 2) Repli sans LLM.
    if not pertinents:
        return {
            "reponse": (
                "Je ne trouve pas ce sujet dans ma base de connaissances. "
                "Pose-moi une question sur les cours (Python, pandas, "
                "statistiques, clustering…)."
            ),
            "sources": [],
            "moteur": "repli_hors_sujet",
        }
    repli = RETRIEVER.repondre(question, k=k)
    repli["moteur"] = "repli_template"
    return repli


if __name__ == "__main__":
    for q in ["bonjour", "c'est quoi le clustering kmeans", "azerty xyz"]:
        print(q, "->", repondre(q)["moteur"])
