"""
tests/test_integration.py — Tests de la couche intégrable (API v1, repli, auth).

Ces tests vérifient que le service fonctionne SANS aucune configuration externe
(pas de Neo4j, pas de clé LLM) grâce aux replis. C'est ce qui garantit que le
repo tourne partout, y compris en intégration continue sur GitHub.
"""

import importlib

from fastapi.testclient import TestClient


def _client(monkeypatch=None):
    import api
    importlib.reload(api)
    return TestClient(api.app)


client = _client()


# ------------------------------------------------------- Repli graphe (networkx)
def test_backend_graphe_par_defaut_est_networkx():
    from services import graph_service
    assert graph_service.backend() == "networkx"


def test_v1_reco_hybride_fonctionne_sans_neo4j():
    r = client.post("/api/v1/graphe/recommandation",
                    json={"profil": "Performant", "concepts_maitrises": ["bases_python"]})
    assert r.status_code == 200
    body = r.json()
    assert body["backend"] == "networkx"
    assert all(reco["niveau"] == "avance" for reco in body["recommandations"])


# ------------------------------------------------------- Repli companion (template)
def test_companion_repli_sans_cle_llm():
    from services import companion
    rep = companion.repondre("c'est quoi une variable en python")
    assert rep["moteur"] in {"repli_template", "aucun_resultat"}
    assert rep["sources"][0]["theme"] == "bases_python"


def test_v1_companion_chat():
    r = client.post("/api/v1/companion/chat", json={"message": "pourquoi standardiser"})
    assert r.status_code == 200
    assert "reponse" in r.json()


# ------------------------------------------------------- Santé & pipeline v1
def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_v1_pipeline():
    r = client.post("/api/v1/pipeline", json={
        "apprenant": {"prenom": "Sarah", "rythme": 40, "engagement": 45, "score": 42},
        "concepts_maitrises": ["bases_python"],
        "historique_scores": [48, 55, 63],
        "question": "c'est quoi un dataframe",
    })
    assert r.status_code == 200
    assert r.json()["recommandations"]


# ------------------------------------------------------- Authentification par clé
def test_auth_bloque_sans_cle(monkeypatch):
    import settings
    monkeypatch.setattr(settings, "API_AUTH_ACTIVE", True)
    monkeypatch.setattr(settings, "API_KEY", "secret123")
    c = _client()
    # sans en-tête -> 401
    assert c.post("/api/v1/profil/segments".replace("segments", "segment"),
                  json={"prenom": "X", "rythme": 10, "score": 50}).status_code == 401
    # avec la bonne clé -> 200
    ok = c.post("/api/v1/profil/segment",
                headers={"X-API-Key": "secret123"},
                json={"prenom": "X", "rythme": 10, "score": 50})
    assert ok.status_code == 200
