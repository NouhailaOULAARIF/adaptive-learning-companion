"""
tests/test_api.py — Tests automatiques du microservice.

On teste chaque axe via le service directement ET via l'API HTTP (TestClient de
FastAPI, qui simule des requêtes sans lancer de serveur). Objectif : garantir
que tout fonctionne et détecter une régression si on modifie le code plus tard.

Lancement :  pytest -v
"""

from fastapi.testclient import TestClient

from api import app
from services import adaptation, knowledge_graph, profiling
from services.dataset import generer_dataset
from services.rag import COMPANION

client = TestClient(app)


# --------------------------------------------------------------- Axe 0
def test_dataset_bornes():
    df = generer_dataset(nb=100, seed=1)
    assert len(df) == 100
    assert df["score"].between(0, 100).all()
    assert df["engagement"].between(0, 100).all()


# --------------------------------------------------------------- Axe 1
def test_profiling_predit_un_profil_connu():
    res = profiling.predire_profil({
        "age": 22, "rythme": 40, "engagement": 45,
        "score": 42, "temps_session": 50, "taux_completion": 40,
    })
    assert res["profil"] in {
        "En difficulté", "En progression", "Autonome", "Performant"
    }


# --------------------------------------------------------------- Axe 2
def test_graphe_prerequis():
    prereqs = knowledge_graph.prerequis_de("machine_learning")
    assert "statistiques" in prereqs
    assert "bases_python" in prereqs


def test_graphe_reco_hybride_respecte_le_niveau():
    recos = knowledge_graph.recommander_hybride("Performant", ["bases_python"])
    assert len(recos) >= 1
    assert all(r["niveau"] == "avance" for r in recos)


def test_graphe_parcours_est_ordonne():
    ordre = knowledge_graph.parcours_conseille("machine_learning", [])
    # bases_python doit venir avant machine_learning
    assert ordre.index("bases_python") < ordre.index("machine_learning")


# --------------------------------------------------------------- Axe 3
def test_rag_trouve_le_bon_theme():
    rep = COMPANION.repondre("c'est quoi une variable en python")
    assert rep["sources"][0]["theme"] == "bases_python"


def test_rag_gere_question_hors_sujet():
    rep = COMPANION.repondre("azerty qwerty xyz")
    assert rep["sources"] == [] or rep["sources"][0]["score"] == 0.0


# --------------------------------------------------------------- Axe 4
def test_adaptation_accelere_si_bons_scores():
    plan = adaptation.adapter([80, 85, 90], niveau_actuel="moyen")
    assert plan["decision"] == "accelerer"
    assert plan["niveau_recommande"] == "avance"


def test_adaptation_remedie_si_mauvais_scores():
    plan = adaptation.adapter([30, 35, 40], niveau_actuel="moyen")
    assert plan["decision"] == "remedier"
    assert plan["niveau_recommande"] == "facile"


# --------------------------------------------------------------- API HTTP
def test_api_racine():
    r = client.get("/")
    assert r.status_code == 200
    assert "integrations" in r.json()


def test_api_segment():
    r = client.post("/api/v1/profil/segment", json={
        "prenom": "Test", "rythme": 40, "engagement": 45, "score": 42,
    })
    assert r.status_code == 200
    assert "profil" in r.json()


def test_api_pipeline_complet():
    r = client.post("/api/v1/pipeline", json={
        "apprenant": {"prenom": "Sarah", "rythme": 40, "engagement": 45, "score": 42},
        "concepts_maitrises": ["bases_python"],
        "historique_scores": [48, 55, 63],
        "question": "c'est quoi un dataframe",
    })
    assert r.status_code == 200
    body = r.json()
    assert body["profil"]["profil"]
    assert body["recommandations"]
    assert body["companion"]["reponse"]


def test_api_validation_score_hors_bornes():
    # score > 100 doit être rejeté par Pydantic (422)
    r = client.post("/recommandation", json={
        "prenom": "X", "rythme": 10, "score": 150,
    })
    assert r.status_code == 422
