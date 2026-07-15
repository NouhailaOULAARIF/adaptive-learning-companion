"""
services/graph_service.py — Façade : Neo4j si disponible, sinon networkx.

C'est le SEUL point d'entrée que l'API utilise pour le graphe. Il décide au
démarrage quel moteur employer :
- Neo4j (réel) si `NEO4J_URI` est configuré et la base joignable ;
- networkx (local, en mémoire) sinon.

Avantage : le reste du code ne sait pas quel moteur tourne. On peut passer du
mode démo au mode production en changeant une variable d'environnement, sans
toucher à l'API ni au front.
"""

from services import knowledge_graph as _local
from services import neo4j_graph as _neo

_backend = None  # "neo4j" ou "networkx", décidé à la première utilisation


def backend() -> str:
    """Renvoie le moteur actif, en l'initialisant au besoin."""
    global _backend
    if _backend is None:
        if _neo.disponible():
            try:
                _neo.synchroniser_domaine()
                _backend = "neo4j"
            except Exception:
                _backend = "networkx"
        else:
            _backend = "networkx"
    return _backend


def _mod():
    return _neo if backend() == "neo4j" else _local


def prerequis_de(concept):
    return _mod().prerequis_de(concept)


def concepts_debloques(concepts_maitrises):
    return _mod().concepts_debloques(concepts_maitrises)


def recommander_hybride(profil, concepts_maitrises, k=3):
    return _mod().recommander_hybride(profil, concepts_maitrises, k=k)


def parcours_conseille(objectif, concepts_maitrises):
    return _mod().parcours_conseille(objectif, concepts_maitrises)


def graphe_complet():
    """Retourne noeuds + arêtes pour la visualisation dans le front."""
    noeuds = [{"id": c} for c in _local.GRAPHE.nodes]
    aretes = [{"source": a, "target": b} for a, b in _local.GRAPHE.edges]
    return {"backend": backend(), "noeuds": noeuds, "aretes": aretes}
