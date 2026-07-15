"""
api.py — Microservice FastAPI, version intégrable.

Ce microservice de personnalisation est conçu pour être consommé par N'IMPORTE
QUELLE plateforme éducative. Il expose une API REST versionnée (/api/v1),
protégée par clé d'API, avec CORS pour un front séparé et des webhooks sortants.

Moteurs "réels" activés selon la configuration (voir settings/.env) :
- graphe de connaissances : Neo4j si configuré, sinon networkx en mémoire ;
- companion RAG : vrai LLM (Groq/Gemini) si une clé est fournie, sinon repli.

Lancement :  uvicorn api:app --reload
Docs auto :  http://127.0.0.1:8000/docs
"""

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

import settings
from models.schemas import (DemandeAdaptation, DemandeParcours, DemandePipeline,
                            DemandeReco, ProfilApprenant, Question)
from security import verifier_cle
from services import adaptation, companion, graph_service, profiling, webhooks
from services.logique import choisir_contenu

app = FastAPI(
    title="Moteur de personnalisation des parcours d'apprentissage",
    description="Microservice adaptatif intégrable : profilage, graphe de "
                "connaissances, companion RAG et adaptation dynamique.",
    version="1.0.0",
)

# CORS : autorise le front (servi sur un autre port/domaine) à appeler l'API.
# allow_credentials=False car l'auth passe par l'en-tête X-API-Key, pas par des
# cookies. C'est ce qui rend "*" valide pour les navigateurs (le couple
# credentials=True + origins="*" est refusé par les navigateurs).
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------- Santé / infos
@app.get("/")
def racine():
    return {
        "service": "Moteur de personnalisation des parcours d'apprentissage",
        "version": "1.0.0",
        "api": "/api/v1",
        "documentation": "/docs",
        "integrations": settings.resume(),
    }


@app.get("/health")
def sante():
    """Sonde de santé pour l'orchestrateur (Docker/Kubernetes) et la plateforme."""
    return {"status": "ok", "integrations": settings.resume()}


def _apprenant_en_dict(p: ProfilApprenant) -> dict:
    return {
        "age": p.age, "rythme": p.rythme, "engagement": p.engagement,
        "score": p.score, "temps_session": p.temps_session,
        "taux_completion": p.taux_completion,
    }


# =====================================================================
#  API v1 — toutes les routes métier, protégées par clé d'API
# =====================================================================
PREFIXE = "/api/v1"
auth = [Depends(verifier_cle)]


@app.post(f"{PREFIXE}/profil/segment", dependencies=auth)
def segmenter(profil: ProfilApprenant):
    """Axe 1 — classe l'apprenant dans un profil type (clustering)."""
    resultat = profiling.predire_profil(_apprenant_en_dict(profil))
    return {"prenom": profil.prenom, **resultat}


@app.get(f"{PREFIXE}/profil/segments", dependencies=auth)
def apercu_segments():
    """Axe 1 — vue d'ensemble des segments découverts."""
    return {"segments": profiling.resume_segments()}


@app.post(f"{PREFIXE}/graphe/recommandation", dependencies=auth)
def reco_hybride(demande: DemandeReco):
    """Axe 2 — recommandation hybride (graphe × profil)."""
    recos = graph_service.recommander_hybride(
        demande.profil, demande.concepts_maitrises, k=demande.k
    )
    return {"backend": graph_service.backend(), "recommandations": recos}


@app.post(f"{PREFIXE}/graphe/parcours", dependencies=auth)
def parcours(demande: DemandeParcours):
    """Axe 2 — parcours d'apprentissage conseillé vers un objectif."""
    ordre = graph_service.parcours_conseille(
        demande.objectif, demande.concepts_maitrises
    )
    return {"objectif": demande.objectif, "parcours": ordre}


@app.get(f"{PREFIXE}/graphe/prerequis/{{concept}}", dependencies=auth)
def prerequis(concept: str):
    """Axe 2 — prérequis d'un concept."""
    return {"concept": concept, "prerequis": graph_service.prerequis_de(concept)}


@app.get(f"{PREFIXE}/graphe", dependencies=auth)
def graphe():
    """Axe 2 — graphe complet (pour la visualisation dans le front)."""
    return graph_service.graphe_complet()


@app.post(f"{PREFIXE}/companion/chat", dependencies=auth)
def chat(question: Question):
    """Axe 3 — réponse du companion (RAG avec vrai LLM si configuré)."""
    return companion.repondre(question.message, k=question.k)


@app.post(f"{PREFIXE}/adaptation", dependencies=auth)
def adapter(demande: DemandeAdaptation):
    """Axe 4 — ajuste difficulté/rythme selon l'historique, notifie la plateforme."""
    plan = adaptation.adapter(demande.historique_scores, demande.niveau_actuel)
    # Événement d'intégration : on prévient la plateforme cliente (si webhook configuré).
    webhooks.notifier("niveau_adapte", plan)
    return plan


@app.post(f"{PREFIXE}/pipeline", dependencies=auth)
def pipeline(demande: DemandePipeline):
    """Orchestration complète des 4 axes en un seul appel."""
    seg = profiling.predire_profil(_apprenant_en_dict(demande.apprenant))
    adapt = adaptation.adapter(demande.historique_scores, niveau_actuel="moyen")
    recos = graph_service.recommander_hybride(
        seg["profil"], demande.concepts_maitrises, k=3
    )
    reponse_companion = companion.repondre(demande.question) if demande.question else None
    webhooks.notifier("pipeline_execute", {"apprenant": demande.apprenant.prenom})
    return {
        "apprenant": demande.apprenant.prenom,
        "profil": seg,
        "adaptation": adapt,
        "recommandations": recos,
        "companion": reponse_companion,
    }


# =====================================================================
#  Routes de compatibilité (sans préfixe) — conservées du projet initial
# =====================================================================
@app.post("/recommandation")
def recommander(profil: ProfilApprenant):
    """Reco basique historique : contenu simplifié / avancé selon le score."""
    return {"contenu": choisir_contenu(profil.score)}
