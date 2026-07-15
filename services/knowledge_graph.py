"""
services/knowledge_graph.py — AXE 2 : Graphe de connaissances & reco hybride.

Intention architecturale
-------------------------
On modélise le SAVOIR sous forme de graphe orienté :
- chaque NŒUD est un concept pédagogique (ex : "pandas", "algorithmes")
- chaque ARÊTE A -> B signifie "A est un prérequis de B"

Pourquoi un graphe ? Parce que l'apprentissage n'est pas linéaire : on ne peut
pas apprendre le machine learning avant les statistiques. Le graphe encode ces
dépendances et permet de calculer automatiquement "que peut apprendre cet
apprenant maintenant ?".

Dans un déploiement réel on utiliserait Neo4j (base de données orientée graphe).
Ici on reste 100 % autonome avec **networkx**, qui offre les mêmes opérations
(voisins, prérequis, plus court chemin) en mémoire, sans serveur externe.

Recommandation HYBRIDE = on combine deux signaux :
1. Le GRAPHE : quels concepts sont "débloqués" (tous leurs prérequis maîtrisés) ?
2. Le PROFIL de l'apprenant (Axe 1) : à quel niveau de difficulté proposer le
   contenu (un profil "En difficulté" reçoit du contenu simplifié, un
   "Performant" du contenu avancé).
"""

import networkx as nx

# --- Définition du domaine : concepts + prérequis + contenus par niveau ---
# Format : concept -> (liste des prérequis, contenus par niveau de difficulté)
DOMAINE = {
    "bases_python": {
        "prerequis": [],
        "contenus": {
            "facile": "Vidéo : variables et types en Python",
            "moyen": "Exercices : boucles et conditions",
            "avance": "Projet : mini-calculatrice",
        },
    },
    "structures_donnees": {
        "prerequis": ["bases_python"],
        "contenus": {
            "facile": "Fiche : listes et dictionnaires",
            "moyen": "Exercices : manipulation de collections",
            "avance": "Défi : implémenter une pile et une file",
        },
    },
    "algorithmes": {
        "prerequis": ["structures_donnees"],
        "contenus": {
            "facile": "Vidéo : notion de complexité",
            "moyen": "Exercices : tri et recherche",
            "avance": "Projet : algorithme de plus court chemin",
        },
    },
    "pandas": {
        "prerequis": ["bases_python"],
        "contenus": {
            "facile": "Vidéo : découvrir les DataFrames",
            "moyen": "Exercices : filtrer et grouper des données",
            "avance": "Projet : nettoyage d'un jeu de données réel",
        },
    },
    "statistiques": {
        "prerequis": [],
        "contenus": {
            "facile": "Fiche : moyenne, médiane, écart-type",
            "moyen": "Exercices : distributions et corrélations",
            "avance": "Étude : tests d'hypothèses",
        },
    },
    "visualisation": {
        "prerequis": ["pandas"],
        "contenus": {
            "facile": "Vidéo : premiers graphiques",
            "moyen": "Exercices : histogrammes et nuages de points",
            "avance": "Projet : tableau de bord interactif",
        },
    },
    "machine_learning": {
        "prerequis": ["pandas", "statistiques", "algorithmes"],
        "contenus": {
            "facile": "Vidéo : c'est quoi un modèle ?",
            "moyen": "Exercices : régression et classification",
            "avance": "Projet : prédire des résultats avec scikit-learn",
        },
    },
}

# Correspondance profil (Axe 1) -> niveau de difficulté du contenu à servir
PROFIL_VERS_NIVEAU = {
    "En difficulté": "facile",
    "En progression": "facile",
    "Autonome": "moyen",
    "Performant": "avance",
}


def construire_graphe():
    """Construit et renvoie le graphe orienté networkx du domaine."""
    G = nx.DiGraph()
    for concept, infos in DOMAINE.items():
        G.add_node(concept, contenus=infos["contenus"])
        for prereq in infos["prerequis"]:
            # arête prereq -> concept : "prereq est nécessaire pour concept"
            G.add_edge(prereq, concept)
    return G


# On construit le graphe une fois au chargement du module (il est immuable)
GRAPHE = construire_graphe()


def prerequis_de(concept):
    """Renvoie TOUS les prérequis (directs et indirects) d'un concept."""
    if concept not in GRAPHE:
        return []
    # les ancêtres dans le graphe = tout ce qui doit être su avant
    return sorted(nx.ancestors(GRAPHE, concept))


def concepts_debloques(concepts_maitrises):
    """Concepts que l'apprenant PEUT commencer maintenant.

    Un concept est débloqué si :
    - il n'est pas déjà maîtrisé, ET
    - tous ses prérequis directs sont maîtrisés.
    """
    maitrises = set(concepts_maitrises)
    debloques = []
    for concept in GRAPHE.nodes:
        if concept in maitrises:
            continue
        prereqs_directs = set(GRAPHE.predecessors(concept))
        if prereqs_directs.issubset(maitrises):
            debloques.append(concept)
    return debloques


def recommander_hybride(profil: str, concepts_maitrises: list, k=3):
    """Recommandation HYBRIDE : graphe (quoi) + profil (à quel niveau).

    Renvoie une liste de recommandations, chacune avec le concept ciblé,
    le niveau de difficulté adapté au profil, et le contenu concret.
    """
    niveau = PROFIL_VERS_NIVEAU.get(profil, "moyen")
    debloques = concepts_debloques(concepts_maitrises)

    # On priorise les concepts qui débloquent le plus de suite derrière eux
    # (ceux qui ont le plus de descendants = les plus "structurants").
    debloques.sort(key=lambda c: len(nx.descendants(GRAPHE, c)), reverse=True)

    recommandations = []
    for concept in debloques[:k]:
        contenus = GRAPHE.nodes[concept]["contenus"]
        recommandations.append({
            "concept": concept,
            "niveau": niveau,
            "contenu": contenus.get(niveau, contenus["moyen"]),
            "debloque_ensuite": sorted(GRAPHE.successors(concept)),
        })
    return recommandations


def parcours_conseille(objectif: str, concepts_maitrises: list):
    """Ordre d'apprentissage conseillé pour atteindre un concept-objectif.

    On prend tous les prérequis manquants + l'objectif, puis on les trie
    dans un ordre respectant les dépendances (tri topologique).
    """
    if objectif not in GRAPHE:
        return []
    maitrises = set(concepts_maitrises)
    necessaires = set(prerequis_de(objectif)) | {objectif}
    a_apprendre = necessaires - maitrises
    # tri topologique global, puis on ne garde que ce qu'il faut apprendre
    ordre = [c for c in nx.topological_sort(GRAPHE) if c in a_apprendre]
    return ordre


if __name__ == "__main__":
    print("Prérequis de machine_learning :", prerequis_de("machine_learning"))
    print("Débloqués si on maîtrise bases_python :",
          concepts_debloques(["bases_python"]))
    print("Reco hybride (Performant) :",
          recommander_hybride("Performant", ["bases_python", "statistiques"]))
    print("Parcours vers machine_learning :",
          parcours_conseille("machine_learning", ["bases_python"]))
