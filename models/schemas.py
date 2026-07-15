"""
models/schemas.py — Schémas Pydantic (contrats d'entrée/sortie de l'API).

Intention architecturale
-------------------------
On centralise ici la FORME des données échangées avec l'API. Pydantic valide
automatiquement chaque requête : si un champ manque ou sort des bornes, FastAPI
renvoie une erreur 422 claire, sans qu'on écrive une seule ligne de vérification.
Cela sépare proprement "à quoi ressemblent les données" (ici) de "que fait-on
avec" (les services).
"""

from typing import List, Optional

from pydantic import BaseModel, Field


class ProfilApprenant(BaseModel):
    """Profil complet d'un apprenant, utilisé pour la segmentation (Axe 1)."""
    prenom: str = Field(description="Prénom de l'apprenant")
    age: int = Field(default=22, ge=15, le=70, description="Âge")
    rythme: int = Field(ge=0, le=100, description="Rythme d'apprentissage (0-100)")
    engagement: int = Field(default=50, ge=0, le=100, description="Engagement (0-100)")
    score: int = Field(ge=0, le=100, description="Score moyen (0-100)")
    temps_session: int = Field(default=40, ge=0, le=180,
                               description="Temps moyen par session en minutes")
    taux_completion: int = Field(default=50, ge=0, le=100,
                                 description="Taux de complétion des modules (0-100)")


class DemandeReco(BaseModel):
    """Demande de recommandation hybride (Axe 2)."""
    profil: str = Field(description="Profil de l'apprenant, ex : 'Autonome'")
    concepts_maitrises: List[str] = Field(
        default_factory=list,
        description="Concepts déjà maîtrisés, ex : ['bases_python']",
    )
    k: int = Field(default=3, ge=1, le=6, description="Nombre de recommandations")


class DemandeParcours(BaseModel):
    """Demande de parcours conseillé vers un objectif (Axe 2)."""
    objectif: str = Field(description="Concept visé, ex : 'machine_learning'")
    concepts_maitrises: List[str] = Field(default_factory=list)


class Question(BaseModel):
    """Message envoyé au companion conversationnel (Axe 3)."""
    message: str = Field(description="Question de l'apprenant en langage naturel")
    k: int = Field(default=2, ge=1, le=4, description="Nombre de passages à récupérer")


class DemandeAdaptation(BaseModel):
    """Demande d'adaptation dynamique à partir d'un historique (Axe 4)."""
    historique_scores: List[float] = Field(
        description="Scores récents, du plus ancien au plus récent",
    )
    niveau_actuel: str = Field(default="moyen",
                               description="Niveau courant : facile / moyen / avance")


class DemandePipeline(BaseModel):
    """Entrée du pipeline complet : combine les 4 axes en un seul appel."""
    apprenant: ProfilApprenant
    concepts_maitrises: List[str] = Field(default_factory=list)
    historique_scores: List[float] = Field(default_factory=list)
    question: Optional[str] = Field(
        default=None, description="Question éventuelle pour le companion",
    )
