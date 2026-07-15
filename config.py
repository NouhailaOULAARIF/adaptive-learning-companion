"""
config.py — Configuration centrale du microservice.

On regroupe ici tous les chemins de fichiers et les constantes du projet.
Avantage architectural : si demain on change l'emplacement des données ou le
nombre de profils, on modifie une seule ligne ici au lieu de fouiller partout.
"""

from pathlib import Path

# Racine du projet (le dossier qui contient ce fichier)
RACINE = Path(__file__).resolve().parent

# Dossiers
DOSSIER_DATA = RACINE / "data"
DOSSIER_MODELES = RACINE / "models_entraines"

# Fichiers générés
FICHIER_DATASET = DOSSIER_DATA / "apprenants.csv"
FICHIER_MODELE_KMEANS = DOSSIER_MODELES / "kmeans.joblib"
FICHIER_SCALER = DOSSIER_MODELES / "scaler.joblib"

# Paramètres du dataset synthétique
NB_APPRENANTS = 500
SEED = 42  # graine de reproductibilité : mêmes données à chaque exécution

# Colonnes numériques utilisées pour le clustering (Axe 1)
FEATURES = ["age", "rythme", "engagement", "score", "temps_session", "taux_completion"]

# Nombre de segments d'apprenants (profils types)
NB_CLUSTERS = 4

# On s'assure que les dossiers existent dès l'import
DOSSIER_DATA.mkdir(exist_ok=True)
DOSSIER_MODELES.mkdir(exist_ok=True)
