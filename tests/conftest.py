"""
tests/conftest.py — Configuration commune aux tests unitaires.

Les tests unitaires doivent être DÉTERMINISTES : ils vérifient la logique et le
mode repli, indépendamment de ta configuration locale (.env). On neutralise donc
Neo4j, le LLM et l'auth AVANT que le code ne lise sa configuration, pour que
`pytest` donne le même résultat sur ta machine et en intégration continue.

Le vrai chemin (Neo4j + LLM réels) est validé séparément par
`tests/e2e_scenarios.py`, qui interroge le serveur en marche.
"""

import importlib
import os

# 1) On vide les variables qui activent les intégrations réelles.
os.environ["NEO4J_URI"] = ""
os.environ["LLM_API_KEY"] = ""
os.environ["API_KEY"] = ""

# 2) On recharge le module settings pour qu'il reprenne ces valeurs vides,
#    même s'il avait déjà été importé (via .env) auparavant.
import settings  # noqa: E402
importlib.reload(settings)
