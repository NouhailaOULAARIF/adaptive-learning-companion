# Guide de test

Trois niveaux, du plus rapide au plus complet.

## Niveau 1 — Tests unitaires (logique interne, sans serveur)

Vérifient chaque axe et l'API en isolation, en mode repli (aucune clé requise).
Rapides, parfaits avant chaque commit et pour l'intégration continue GitHub.

```bash
pytest -v
```

Attendu : `20 passed`.

## Niveau 2 — Test de bout en bout (serveur réel + Neo4j + LLM)

Interroge le vrai serveur en marche. C'est le test qui valide le chemin réel
(Neo4j, LLM Groq) et tous les cas limites.

```bash
# 1) démarrer l'API (et Neo4j/LLM si configurés)
uvicorn api:app --port 8010
# 2) dans un autre terminal
python tests/e2e_scenarios.py
```

Le script couvre : santé, segmentation (+ entrées invalides refusées), reco par
profil, absence de doublons, prérequis, parcours, objectif inconnu, graphe,
companion (question du cours / salutation / hors-sujet), adaptation (accélérer /
remédier / démarrage), pipeline complet et authentification. Sortie attendue :
`RÉSULTAT : N OK / 0 échec(s)`.

Pour tester l'authentification, démarre l'API avec une clé :

```bash
# Windows PowerShell
$env:API_KEY="secret123"; uvicorn api:app --port 8010
# puis
$env:API_KEY="secret123"; python tests/e2e_scenarios.py
```

## Niveau 3 — Test manuel de l'interface

Avec l'API (8010) et le front (`npm run dev`) lancés, vérifier chaque écran :

1. **Tableau de bord** : 4 segments s'affichent, les barres sont proportionnelles.
2. **Profil apprenant** : saisir un apprenant faible (score 30) → profil « En
   difficulté » ; un apprenant fort (score 95) → « Performant ».
3. **Graphe & reco** : le graphe s'affiche avec les flèches ; choisir un profil
   « Performant » → recommandations au niveau « avancé », sans répétition.
4. **Companion** : poser une question du cours → réponse avec sources ; dire
   « bonjour » → salutation ; question hors-sujet → réponse polie sans planter.
5. **Adaptation** : scores `80,85,90` → « accélérer » ; `30,35,40` → « remédier ».
6. **Bandeau latéral** : indique « Graphe : actif » et « LLM : groq actif » quand
   les services réels tournent.

## Cas limites à connaître

- Entrées invalides (score > 100, champ manquant) → l'API renvoie **422** avec un
  message clair : c'est **voulu**, la validation Pydantic protège le service.
- Sans clé LLM, le companion bascule sur le mode gabarit : c'est normal, pas un
  bug. `GET /health` indique toujours l'état réel des intégrations.
