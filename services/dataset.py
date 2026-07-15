"""
services/dataset.py — AXE 0 : Génération du dataset synthétique.

Intention architecturale
-------------------------
Un projet de personnalisation a besoin de données d'apprenants. Comme on n'a pas
de vraie base d'utilisateurs, on FABRIQUE des données réalistes avec NumPy.

Idées clés :
- `seed` (graine) : on fixe le hasard pour obtenir TOUJOURS le même dataset.
  C'est essentiel pour que les résultats soient reproductibles et débogables.
- `rng.normal(moyenne, ecart_type)` : génère des valeurs autour d'une moyenne,
  ce qui est plus réaliste qu'un hasard uniforme (les gens se regroupent autour
  de valeurs "typiques").
- `np.clip(x, min, max)` : force chaque valeur à rester dans des bornes valides
  (ex : un score reste entre 0 et 100, jamais -12 ou 130).

Le résultat est sauvegardé en CSV pour être réutilisé par les autres modules.
"""

import numpy as np
import pandas as pd

from config import FICHIER_DATASET, NB_APPRENANTS, SEED

# Matières possibles et prénoms pour rendre le dataset lisible
MATIERES = ["math", "science", "langue", "histoire", "informatique"]
PRENOMS = [
    "Sarah", "Nouhaila", "Yassine", "Amine", "Lina", "Omar", "Salma",
    "Karim", "Ines", "Mehdi", "Rania", "Adam", "Hiba", "Anas", "Malak",
]


def generer_dataset(nb=NB_APPRENANTS, seed=SEED, sauvegarder=True):
    """Génère un DataFrame d'apprenants synthétiques.

    Chaque apprenant a des caractéristiques corrélées de façon réaliste :
    un fort engagement tend à faire monter le score et le taux de complétion.
    """
    rng = np.random.default_rng(seed)

    # --- Caractéristiques de base, tirées autour de moyennes réalistes ---
    age = np.clip(rng.normal(24, 6, nb), 15, 60).astype(int)
    rythme = np.clip(rng.normal(50, 20, nb), 0, 100)          # vitesse d'apprentissage
    engagement = np.clip(rng.normal(55, 22, nb), 0, 100)      # assiduité / motivation

    # --- Caractéristiques DÉPENDANTES (corrélées) ---
    # Le score dépend en partie de l'engagement + un peu de bruit aléatoire.
    bruit = rng.normal(0, 12, nb)
    score = np.clip(0.6 * engagement + 0.2 * rythme + 20 + bruit, 0, 100)

    # Temps moyen par session (minutes) : lié au rythme (les plus rapides passent moins de temps)
    temps_session = np.clip(rng.normal(40, 15, nb) - 0.15 * rythme, 5, 120)

    # Taux de complétion des modules : lié à l'engagement
    taux_completion = np.clip(0.8 * engagement + rng.normal(0, 10, nb), 0, 100)

    # --- Colonnes descriptives ---
    prenoms = rng.choice(PRENOMS, nb)
    matieres = rng.choice(MATIERES, nb)

    df = pd.DataFrame({
        "id": np.arange(1, nb + 1),
        "prenom": prenoms,
        "age": age,
        "matiere": matieres,
        "rythme": rythme.round(1),
        "engagement": engagement.round(1),
        "score": score.round(1),
        "temps_session": temps_session.round(1),
        "taux_completion": taux_completion.round(1),
    })

    if sauvegarder:
        df.to_csv(FICHIER_DATASET, index=False)

    return df


def charger_dataset():
    """Charge le dataset depuis le CSV. Le génère s'il n'existe pas encore."""
    if not FICHIER_DATASET.exists():
        return generer_dataset()
    return pd.read_csv(FICHIER_DATASET)


if __name__ == "__main__":
    # Permet de lancer :  python -m services.dataset
    d = generer_dataset()
    print(f"Dataset généré : {len(d)} apprenants -> {FICHIER_DATASET}")
    print(d.head())
    print(d.describe().round(1))
