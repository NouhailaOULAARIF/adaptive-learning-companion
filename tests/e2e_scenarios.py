"""
tests/e2e_scenarios.py — Test de bout en bout de TOUS les scénarios.

Contrairement aux tests unitaires (qui tournent en mode repli), ce script
interroge le VRAI serveur en marche : il valide donc le chemin réel avec Neo4j
et le LLM si tu les as configurés. Il couvre les 4 axes, le pipeline, les cas
limites (entrées invalides, historique vide, concept inconnu, salutation,
question hors-sujet) et l'authentification.

Utilisation :
    # 1) démarre l'API (uvicorn api:app --port 8010) et, si tu veux, Neo4j/LLM
    # 2) lance :
    python tests/e2e_scenarios.py
    # ou avec une base/clé personnalisées :
    BASE=http://localhost:8010 API_KEY=... python tests/e2e_scenarios.py

Aucune dépendance externe : uniquement la bibliothèque standard Python.
"""

import json
import os
import sys
import urllib.error
import urllib.request

BASE = os.getenv("BASE", "http://localhost:8010")
API_KEY = os.getenv("API_KEY", "")

_ok = 0
_ko = 0


# --------------------------------------------------------- petites fonctions HTTP
def _appel(methode, chemin, corps=None):
    url = BASE + chemin
    data = json.dumps(corps).encode() if corps is not None else None
    req = urllib.request.Request(url, data=data, method=methode)
    req.add_header("Content-Type", "application/json")
    if API_KEY:
        req.add_header("X-API-Key", API_KEY)
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        # on renvoie le code même en cas d'erreur (utile pour tester les 401/422)
        try:
            return e.code, json.loads(e.read().decode())
        except Exception:
            return e.code, {}


def verifier(nom, condition):
    """Affiche [OK]/[ÉCHEC] et compte les résultats."""
    global _ok, _ko
    if condition:
        _ok += 1
        print(f"  [OK]    {nom}")
    else:
        _ko += 1
        print(f"  [ÉCHEC] {nom}")


def section(titre):
    print(f"\n=== {titre} ===")


# ============================================================ SANTÉ
def test_sante():
    section("Santé & intégrations")
    code, body = _appel("GET", "/health")
    verifier("GET /health répond 200", code == 200)
    verifier("statut = ok", body.get("status") == "ok")
    integ = body.get("integrations", {})
    print(f"    -> Neo4j: {integ.get('neo4j')} | LLM: {integ.get('llm')}")


# ============================================================ AXE 1
def test_profilage():
    section("Axe 1 — Profilage & segmentation")
    profils_valides = {"En difficulté", "En progression", "Autonome", "Performant"}

    code, body = _appel("POST", "/api/v1/profil/segment",
                        {"prenom": "Sarah", "rythme": 40, "engagement": 45, "score": 42})
    verifier("segmentation d'un apprenant faible", code == 200 and body.get("profil") in profils_valides)

    code, body = _appel("POST", "/api/v1/profil/segment",
                        {"prenom": "Max", "rythme": 95, "engagement": 95, "score": 95,
                         "temps_session": 30, "taux_completion": 95})
    verifier("segmentation d'un apprenant fort", code == 200 and body.get("profil") in profils_valides)

    # Cas limite : score hors bornes -> doit être refusé (422)
    code, _ = _appel("POST", "/api/v1/profil/segment",
                     {"prenom": "X", "rythme": 10, "score": 150})
    verifier("score > 100 refusé (422)", code == 422)

    # Cas limite : champ obligatoire manquant -> 422
    code, _ = _appel("POST", "/api/v1/profil/segment", {"prenom": "X"})
    verifier("champ obligatoire manquant refusé (422)", code == 422)

    code, body = _appel("GET", "/api/v1/profil/segments")
    verifier("aperçu des segments (4 groupes)", code == 200 and len(body.get("segments", [])) == 4)


# ============================================================ AXE 2
def test_graphe():
    section("Axe 2 — Graphe & recommandation hybride")
    # Le niveau doit s'adapter au profil
    attendus = {"En difficulté": "facile", "Autonome": "moyen", "Performant": "avance"}
    for profil, niveau in attendus.items():
        code, body = _appel("POST", "/api/v1/graphe/recommandation",
                            {"profil": profil, "concepts_maitrises": ["bases_python"]})
        recos = body.get("recommandations", [])
        bon_niveau = recos and all(r["niveau"] == niveau for r in recos)
        verifier(f"reco pour '{profil}' au niveau '{niveau}'", code == 200 and bon_niveau)

    # PAS de doublons dans les recommandations (bug corrigé)
    code, body = _appel("POST", "/api/v1/graphe/recommandation",
                        {"profil": "Performant", "concepts_maitrises": ["bases_python"]})
    recos = body.get("recommandations", [])
    concepts = [r["concept"] for r in recos]
    verifier("aucun concept recommandé en double", len(concepts) == len(set(concepts)))
    if recos:
        succ = recos[0]["debloque_ensuite"]
        verifier("aucun doublon dans 'debloque_ensuite'", len(succ) == len(set(succ)))

    # Prérequis (transitifs)
    code, body = _appel("GET", "/api/v1/graphe/prerequis/machine_learning")
    prereqs = body.get("prerequis", [])
    verifier("prérequis de machine_learning contiennent statistiques + bases_python",
             "statistiques" in prereqs and "bases_python" in prereqs)

    # Parcours ordonné
    code, body = _appel("POST", "/api/v1/graphe/parcours",
                        {"objectif": "machine_learning", "concepts_maitrises": []})
    parcours = body.get("parcours", [])
    ordre_ok = "bases_python" in parcours and parcours.index("bases_python") < parcours.index("machine_learning")
    verifier("parcours : bases_python avant machine_learning", ordre_ok)

    # Cas limite : objectif inconnu -> parcours vide, pas d'erreur
    code, body = _appel("POST", "/api/v1/graphe/parcours",
                        {"objectif": "concept_inexistant", "concepts_maitrises": []})
    verifier("objectif inconnu géré sans erreur", code == 200 and body.get("parcours") == [])

    # Graphe complet pour la visualisation
    code, body = _appel("GET", "/api/v1/graphe")
    verifier("graphe complet (nœuds + arêtes)",
             code == 200 and body.get("noeuds") and body.get("aretes"))
    print(f"    -> moteur graphe actif : {body.get('backend')}")


# ============================================================ AXE 3
def test_companion():
    section("Axe 3 — Companion (RAG)")
    # Question couverte par la base -> réponse + sources
    code, body = _appel("POST", "/api/v1/companion/chat",
                        {"message": "c'est quoi le clustering K-Means"})
    verifier("réponse à une question du cours", code == 200 and len(body.get("reponse", "")) > 0)
    print(f"    -> moteur : {body.get('moteur')}")

    # Salutation. Avec un vrai LLM, elle doit être accueillie (pas de 'pas trouvé').
    # Sans LLM (mode repli), on vérifie seulement qu'une réponse est renvoyée.
    _, sante = _appel("GET", "/health")
    llm_actif = "actif" in sante.get("integrations", {}).get("llm", "")
    code, body = _appel("POST", "/api/v1/companion/chat", {"message": "bonjour"})
    rep = body.get("reponse", "").lower()
    if llm_actif:
        verifier("salutation accueillie par le LLM",
                 code == 200 and "ne trouve pas" not in rep and len(rep) > 0)
    else:
        verifier("salutation renvoie une réponse (mode repli)", code == 200 and len(rep) > 0)

    # Question totalement hors-sujet -> géré proprement
    code, body = _appel("POST", "/api/v1/companion/chat",
                        {"message": "quelle est la recette du couscous"})
    verifier("question hors-sujet gérée sans planter", code == 200 and len(body.get("reponse", "")) > 0)


# ============================================================ AXE 4
def test_adaptation():
    section("Axe 4 — Adaptation dynamique")
    cas = [
        ([80, 85, 90], "accelerer"),
        ([30, 35, 40], "remedier"),
        ([50, 55, 62], None),   # zone intermédiaire : on vérifie juste que ça répond
        ([], "demarrage"),
    ]
    for scores, decision in cas:
        code, body = _appel("POST", "/api/v1/adaptation",
                            {"historique_scores": scores, "niveau_actuel": "moyen"})
        if decision:
            verifier(f"scores {scores} -> décision '{decision}'",
                     code == 200 and body.get("decision") == decision)
        else:
            verifier(f"scores {scores} -> une décision est renvoyée",
                     code == 200 and "decision" in body)


# ============================================================ PIPELINE
def test_pipeline():
    section("Pipeline complet (4 axes en un appel)")
    code, body = _appel("POST", "/api/v1/pipeline", {
        "apprenant": {"prenom": "Sarah", "rythme": 40, "engagement": 45, "score": 42},
        "concepts_maitrises": ["bases_python"],
        "historique_scores": [48, 55, 63],
        "question": "c'est quoi un dataframe",
    })
    verifier("pipeline renvoie profil + adaptation + recommandations + companion",
             code == 200 and body.get("profil") and body.get("adaptation")
             and body.get("recommandations") and body.get("companion"))


# ============================================================ AUTH (optionnel)
def test_auth():
    section("Authentification (si API_KEY configurée)")
    if not API_KEY:
        print("    (ignoré : aucune API_KEY définie côté serveur)")
        return
    # Appel SANS clé -> 401
    req = urllib.request.Request(BASE + "/api/v1/profil/segments", method="GET")
    try:
        urllib.request.urlopen(req, timeout=10)
        verifier("appel sans clé bloqué (401)", False)
    except urllib.error.HTTPError as e:
        verifier("appel sans clé bloqué (401)", e.code == 401)


def main():
    print(f"Serveur testé : {BASE}")
    try:
        _appel("GET", "/health")
    except Exception:
        print("\n❌ Impossible de joindre le serveur. Lance d'abord : uvicorn api:app --port 8010")
        sys.exit(1)

    test_sante()
    test_profilage()
    test_graphe()
    test_companion()
    test_adaptation()
    test_pipeline()
    test_auth()

    print(f"\n================ RÉSULTAT : {_ok} OK / {_ko} échec(s) ================")
    sys.exit(1 if _ko else 0)


if __name__ == "__main__":
    main()
