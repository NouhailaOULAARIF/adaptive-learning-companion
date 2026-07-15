# AI Companion adaptatif — personnalisation des parcours d'apprentissage

Microservice **FastAPI** qui personnalise le parcours d'un apprenant à partir de
son profil et de sa performance. Il est **intégrable par n'importe quelle
plateforme éducative** via une API REST versionnée, et fourni avec une **interface
React** de démonstration.

Le projet est organisé en **4 axes** combinés dans un pipeline unique. Il repose
sur un principe : **vrai service quand il est configuré, repli local sinon.**

- **Graphe de connaissances** : **Neo4j** réel si `NEO4J_URI` est fourni, sinon
  networkx en mémoire.
- **Companion RAG** : **vrai LLM** (Groq ou Gemini, gratuits) si une clé est
  fournie, sinon génération par gabarit.

Résultat : le dépôt tourne partout (y compris en CI sur GitHub) sans aucune clé,
et bascule automatiquement sur les vrais services dès qu'on les configure.

## Architecture

```
AI_Companion/
├── api.py                      # API REST : routes /api/v1 (auth, CORS, webhooks)
├── main.py                     # Démo hors-ligne du pipeline (python main.py)
├── settings.py                 # Configuration par variables d'environnement (.env)
├── security.py                 # Authentification par clé d'API (X-API-Key)
├── config.py                   # Chemins et constantes du dataset/modèles
├── Dockerfile, docker-compose.yml   # Neo4j + API en une commande
├── .env.example                # Modèle de configuration (clés, URI)
├── models/
│   └── schemas.py              # Contrats de données (Pydantic)
├── services/
│   ├── dataset.py              # Axe 0 : données synthétiques (NumPy / pandas)
│   ├── profiling.py            # Axe 1 : segmentation (K-Means / scikit-learn)
│   ├── knowledge_graph.py      # Axe 2 : graphe networkx (repli)
│   ├── neo4j_graph.py          # Axe 2 : graphe Neo4j réel (Cypher)
│   ├── graph_service.py        # Axe 2 : façade Neo4j ↔ networkx
│   ├── rag.py                  # Axe 3 : récupération TF-IDF (repli)
│   ├── llm.py                  # Axe 3 : client LLM Groq/Gemini
│   ├── companion.py            # Axe 3 : RAG réel (retrieval + génération LLM)
│   ├── adaptation.py           # Axe 4 : adaptation dynamique
│   └── webhooks.py             # Notifications sortantes vers la plateforme
├── frontend/                   # Interface React (Vite) : dashboard, chat, graphe…
└── tests/
    └── test_api.py, test_integration.py   # 20 tests (services + API v1 + replis)
```

Le principe est celui d'un **microservice** : `api.py` reste une couche fine qui
reçoit les requêtes HTTP et délègue à des services spécialisés, testables
indépendamment.

## Les 4 axes

**Axe 0 — Données (`services/dataset.py`).** On fabrique 500 apprenants
synthétiques avec NumPy. Une graine (`seed`) rend les données reproductibles ;
`rng.normal` donne des distributions réalistes ; `np.clip` garde chaque valeur
dans ses bornes. Certaines colonnes sont corrélées (un fort engagement fait
monter le score) pour que le clustering ait du sens.

**Axe 1 — Profilage (`services/profiling.py`).** K-Means regroupe les apprenants
en 4 segments après standardisation des variables. On donne ensuite un sens à
chaque cluster en le triant par score moyen : *En difficulté → En progression →
Autonome → Performant*. Le modèle est sauvegardé (joblib) pour classer un nouvel
apprenant sans ré-entraîner.

**Axe 2 — Graphe de connaissances (`services/knowledge_graph.py`).** Le savoir
est un graphe orienté (networkx) où chaque arête `A → B` signifie « A est un
prérequis de B ». On calcule automatiquement les concepts *débloqués* (tous leurs
prérequis maîtrisés) et le *parcours conseillé* (tri topologique) vers un
objectif. La reco est **hybride** : le graphe décide *quoi* apprendre, le profil
(Axe 1) décide *à quel niveau* de difficulté. En production, networkx serait
remplacé par Neo4j sans changer l'interface.

**Axe 3 — Companion RAG (`services/rag.py`).** Architecture RAG (Retrieval-
Augmented Generation) : on récupère d'abord les passages pertinents d'une base de
connaissances (vectorisation TF-IDF + similarité cosinus), puis on compose une
réponse ancrée dans ces passages, avec ses sources. Pour passer à un vrai LLM, on
remplacerait la génération par gabarit par un appel modèle — le reste ne bouge pas.

**Axe 4 — Adaptation dynamique (`services/adaptation.py`).** À partir de
l'historique des scores, une petite machine à décision ajuste la difficulté :
accélérer si la moyenne est haute, remédier si elle est basse, consolider ou
progresser selon la tendance. C'est ce qui rend le parcours *adaptatif* dans le
temps et alimente l'Axe 2 avec le bon niveau.

**Pipeline complet (`POST /pipeline`).** Un seul appel enchaîne les axes :
segmenter (1) → adapter (4) → recommander (2) → répondre (3). C'est la
démonstration que les axes communiquent entre eux.

## Installation & lancement

### Option A — Backend seul (mode repli, aucune clé)

```bash
python -m venv venv
venv\Scripts\activate        # Windows  (macOS/Linux : source venv/bin/activate)
pip install -r requirements.txt

python main.py               # démo des 4 axes dans le terminal
uvicorn api:app --reload     # API + docs sur http://127.0.0.1:8000/docs
pytest -v                    # 20 tests
```

### Option B — Services réels (Neo4j + LLM)

1. Copier `.env.example` vers `.env` et remplir les valeurs.
2. Créer une clé LLM gratuite (Groq : https://console.groq.com/keys) → `LLM_API_KEY`.
3. Lancer Neo4j + l'API avec Docker :

```bash
docker compose up          # Neo4j (http://localhost:7474) + API (http://localhost:8000)
```

Sans Docker, on peut aussi pointer `NEO4J_URI` vers une base **Neo4j Aura** (cloud
gratuit). Dès que `NEO4J_URI` et `LLM_API_KEY` sont présents, le service utilise
les vrais moteurs ; `GET /health` indique l'état des intégrations.

### Interface React

```bash
cd frontend
npm install
npm run dev                  # interface sur http://localhost:5173 (proxy vers l'API)
```

L'interface propose : tableau de bord des segments, fiche profil (segmentation en
direct), visualisation du graphe + recommandation hybride, chat avec le companion,
et simulation de l'adaptation dynamique.

## Principaux endpoints (préfixe `/api/v1`)

| Méthode | Route | Axe | Rôle |
|--------|-------|-----|------|
| GET  | `/health` | — | État du service et des intégrations |
| POST | `/api/v1/profil/segment` | 1 | Classe un apprenant dans un profil type |
| GET  | `/api/v1/profil/segments` | 1 | Vue d'ensemble des segments |
| POST | `/api/v1/graphe/recommandation` | 2 | Recommandation hybride (graphe + profil) |
| POST | `/api/v1/graphe/parcours` | 2 | Parcours conseillé vers un objectif |
| GET  | `/api/v1/graphe/prerequis/{concept}` | 2 | Prérequis d'un concept |
| GET  | `/api/v1/graphe` | 2 | Graphe complet (pour la visualisation) |
| POST | `/api/v1/companion/chat` | 3 | Réponse du companion (RAG + LLM) |
| POST | `/api/v1/adaptation` | 4 | Ajuste difficulté/rythme selon l'historique |
| POST | `/api/v1/pipeline` | 1→4 | Orchestration complète en un appel |

Authentification : si `API_KEY` est configurée, chaque appel doit porter l'en-tête
`X-API-Key`. Détails d'intégration dans **INTEGRATION.md**.

### Exemple d'appel du pipeline

```json
POST /api/v1/pipeline
{
  "apprenant": {"prenom": "Sarah", "rythme": 40, "engagement": 45, "score": 42},
  "concepts_maitrises": ["bases_python"],
  "historique_scores": [48, 55, 63],
  "question": "c'est quoi un dataframe"
}
```

## Notes de conception

- **100 % autonome** : Neo4j est remplacé par networkx (graphe en mémoire) et le
  LLM du RAG par TF-IDF + gabarits. L'architecture reste identique à une version
  production ; seuls les composants d'infrastructure changeraient.
- **Séparation des responsabilités** : données / profilage / graphe / RAG /
  adaptation sont indépendants, ce qui rend chaque axe testable seul.
- **Reproductibilité** : `seed` fixe garantit les mêmes résultats à chaque
  exécution.
