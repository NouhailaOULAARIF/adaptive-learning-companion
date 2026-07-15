# Guide d'intégration

Ce microservice est un **moteur de personnalisation** indépendant. N'importe
quelle plateforme éducative peut le consommer via son API REST, sans connaître
son fonctionnement interne. Ce document décrit le contrat d'intégration.

## Principe

La plateforme cliente reste maîtresse de ses données et de son interface. Elle
appelle le moteur pour obtenir :

- le **profil** d'un apprenant (segmentation),
- des **recommandations** de contenus (graphe de connaissances + profil),
- des **réponses** du companion pédagogique (RAG),
- une **décision d'adaptation** (montée/baisse de difficulté).

Le moteur ne stocke aucune donnée personnelle sensible : il reçoit des
caractéristiques d'apprentissage (scores, engagement…) et renvoie des décisions.

## 1. Authentification

Toutes les routes `/api/v1/*` sont protégées par une clé d'API. La plateforme
envoie cette clé dans l'en-tête HTTP :

```
X-API-Key: <clé secrète partagée>
```

La clé est configurée côté serveur via la variable d'environnement `API_KEY`.
En développement, laisser `API_KEY` vide désactive l'authentification.

## 2. Contrats de données

Les entrées/sorties sont validées par Pydantic (schéma OpenAPI complet sur
`/docs`). Exemples principaux :

**Segmentation** — `POST /api/v1/profil/segment`
```json
{ "prenom": "Sarah", "rythme": 40, "engagement": 45, "score": 42 }
→ { "prenom": "Sarah", "cluster": 3, "profil": "En progression" }
```

**Recommandation hybride** — `POST /api/v1/graphe/recommandation`
```json
{ "profil": "Performant", "concepts_maitrises": ["bases_python"], "k": 3 }
→ { "backend": "neo4j", "recommandations": [
     { "concept": "pandas", "niveau": "avance", "contenu": "…",
       "debloque_ensuite": ["visualisation", "machine_learning"] } ] }
```

**Companion (RAG)** — `POST /api/v1/companion/chat`
```json
{ "message": "c'est quoi le clustering ?" }
→ { "reponse": "…", "sources": [ … ], "moteur": "llm:groq" }
```

**Adaptation** — `POST /api/v1/adaptation`
```json
{ "historique_scores": [48, 55, 63], "niveau_actuel": "facile" }
→ { "niveau_recommande": "moyen", "decision": "progresser", "message": "…" }
```

**Pipeline complet** — `POST /api/v1/pipeline` combine les quatre en une réponse.

## 3. Webhooks (notifications sortantes)

Pour une intégration « push », la plateforme peut fournir une URL via la variable
`WEBHOOK_URL`. Le moteur y envoie un POST lors d'événements pédagogiques :

```json
POST <WEBHOOK_URL>
{ "evenement": "niveau_adapte",
  "donnees": { "niveau_recommande": "moyen", "decision": "progresser", … } }
```

Événements émis actuellement : `niveau_adapte`, `pipeline_execute`. L'échec d'un
webhook n'interrompt jamais la réponse faite à l'utilisateur.

## 4. Déploiement

Le service est livré avec un `Dockerfile` et un `docker-compose.yml` (API + Neo4j).
Il expose une sonde `GET /health` pour les orchestrateurs (Docker/Kubernetes) et
le monitoring de la plateforme cliente. La configuration se fait entièrement par
variables d'environnement (voir `.env.example`), donc aucune donnée sensible n'est
présente dans le code.

## 5. Étapes concrètes pour une plateforme

1. Déployer le service (Docker) et définir `API_KEY`.
2. Configurer `NEO4J_URI` et `LLM_API_KEY` pour activer les moteurs réels.
3. Depuis la plateforme, appeler `/api/v1/*` avec l'en-tête `X-API-Key`.
4. (Optionnel) Renseigner `WEBHOOK_URL` pour recevoir les événements.
5. Adapter le graphe de connaissances (`services/knowledge_graph.py`,
   dictionnaire `DOMAINE`) au catalogue de contenus de la plateforme.
