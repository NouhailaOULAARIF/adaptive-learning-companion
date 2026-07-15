"""
services/neo4j_graph.py — Graphe de connaissances RÉEL sur Neo4j.

Intention
---------
On stocke le graphe des concepts dans une vraie base orientée graphe, Neo4j.
Modèle : des nœuds `(:Concept {nom})` reliés par `(:Concept)-[:PREREQUIS_DE]->(:Concept)`.
Les mêmes questions que la version networkx sont répondues ici en **Cypher**,
le langage de requête de Neo4j :
- prérequis (directs et transitifs) : chemin de longueur variable ;
- concepts débloqués : ceux dont tous les prérequis directs sont maîtrisés ;
- parcours conseillé : on récupère les dépendances et on ordonne côté Python.

Ce module ne s'active que si `NEO4J_URI` est configuré (voir settings). La façade
`graph_service` s'occupe de basculer vers networkx si Neo4j n'est pas là.
"""

import settings
from services.knowledge_graph import DOMAINE, PROFIL_VERS_NIVEAU

_driver = None


def _get_driver():
    """Crée (une seule fois) le driver Neo4j. Import paresseux du paquet."""
    global _driver
    if _driver is None:
        from neo4j import GraphDatabase  # import ici pour rester optionnel
        _driver = GraphDatabase.driver(
            settings.NEO4J_URI,
            auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD),
        )
    return _driver


def disponible() -> bool:
    """Teste la connexion. False si Neo4j n'est pas configuré ou injoignable."""
    if not settings.NEO4J_ACTIVE:
        return False
    try:
        _get_driver().verify_connectivity()
        return True
    except Exception:
        return False


def synchroniser_domaine():
    """Charge le DOMAINE (défini une seule fois) dans Neo4j de façon idempotente.

    MERGE crée le nœud/la relation s'ils n'existent pas, sinon ne double pas.
    On peut donc relancer sans risque de doublon.
    """
    driver = _get_driver()
    with driver.session() as session:
        # 1) Nettoyage : si des doublons existent (anciens essais), on garde un
        #    seul nœud par nom et on supprime les autres avec leurs relations.
        session.run(
            "MATCH (c:Concept) "
            "WITH c.nom AS nom, collect(c) AS noeuds "
            "WHERE size(noeuds) > 1 "
            "UNWIND noeuds[1..] AS doublon "
            "DETACH DELETE doublon"
        )
        # 2) Contrainte d'unicité : empêche définitivement les doublons futurs.
        session.run(
            "CREATE CONSTRAINT concept_nom IF NOT EXISTS "
            "FOR (c:Concept) REQUIRE c.nom IS UNIQUE"
        )
        # 3) Chargement idempotent des concepts et de leurs prérequis.
        for concept, infos in DOMAINE.items():
            session.run(
                "MERGE (c:Concept {nom: $nom}) "
                "SET c.contenus = $contenus",
                nom=concept,
                contenus=list(infos["contenus"].values()),
            )
            for prereq in infos["prerequis"]:
                session.run(
                    "MERGE (a:Concept {nom: $a}) "
                    "MERGE (b:Concept {nom: $b}) "
                    "MERGE (a)-[:PREREQUIS_DE]->(b)",
                    a=prereq, b=concept,
                )


def prerequis_de(concept: str) -> list:
    """Tous les prérequis (transitifs) via un chemin de longueur variable."""
    driver = _get_driver()
    with driver.session() as session:
        res = session.run(
            "MATCH (p:Concept)-[:PREREQUIS_DE*1..]->(c:Concept {nom: $nom}) "
            "RETURN DISTINCT p.nom AS nom ORDER BY nom",
            nom=concept,
        )
        return [r["nom"] for r in res]


def concepts_debloques(concepts_maitrises: list) -> list:
    """Concepts non maîtrisés dont TOUS les prérequis directs sont maîtrisés."""
    maitrises = set(concepts_maitrises)
    driver = _get_driver()
    with driver.session() as session:
        res = session.run("MATCH (c:Concept) RETURN DISTINCT c.nom AS nom")
        tous = [r["nom"] for r in res]
        debloques = []
        for c in tous:
            if c in maitrises:
                continue
            r2 = session.run(
                "MATCH (p:Concept)-[:PREREQUIS_DE]->(c:Concept {nom: $nom}) "
                "RETURN collect(DISTINCT p.nom) AS prereqs",
                nom=c,
            )
            prereqs = set(r2.single()["prereqs"])
            if prereqs.issubset(maitrises):
                debloques.append(c)
    return debloques


def recommander_hybride(profil: str, concepts_maitrises: list, k: int = 3) -> list:
    """Reco hybride : concepts débloqués (Neo4j) × niveau selon le profil."""
    niveau = PROFIL_VERS_NIVEAU.get(profil, "moyen")
    debloques = concepts_debloques(concepts_maitrises)

    # Priorise les concepts les plus structurants (le plus de descendants).
    driver = _get_driver()
    recommandations = []
    with driver.session() as session:
        def nb_descendants(c):
            r = session.run(
                "MATCH (c:Concept {nom: $nom})-[:PREREQUIS_DE*1..]->(d) "
                "RETURN count(DISTINCT d) AS n", nom=c,
            )
            return r.single()["n"]

        debloques.sort(key=nb_descendants, reverse=True)
        for concept in debloques[:k]:
            contenu = DOMAINE[concept]["contenus"].get(niveau)
            succ = session.run(
                "MATCH (c:Concept {nom: $nom})-[:PREREQUIS_DE]->(s) "
                "RETURN collect(DISTINCT s.nom) AS s", nom=concept,
            ).single()["s"]
            recommandations.append({
                "concept": concept,
                "niveau": niveau,
                "contenu": contenu,
                "debloque_ensuite": sorted(set(succ)),
            })
    return recommandations


def parcours_conseille(objectif: str, concepts_maitrises: list) -> list:
    """Ordre d'apprentissage : prérequis manquants + objectif, triés par dépendance."""
    # Objectif inconnu : pas de parcours (même comportement que la version networkx).
    if objectif not in DOMAINE:
        return []
    maitrises = set(concepts_maitrises)
    necessaires = set(prerequis_de(objectif)) | {objectif}
    a_apprendre = necessaires - maitrises
    # On ordonne selon le nombre de prérequis (les plus fondamentaux d'abord).
    return sorted(a_apprendre, key=lambda c: len(prerequis_de(c)))


def fermer():
    global _driver
    if _driver is not None:
        _driver.close()
        _driver = None
