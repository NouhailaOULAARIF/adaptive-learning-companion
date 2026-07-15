"""
services/profiling.py — AXE 1 : Profilage & segmentation des apprenants.

Intention architecturale
-------------------------
On veut regrouper automatiquement les apprenants en quelques "profils types"
(ex : en difficulté, autonome, rapide, très engagé) SANS les étiqueter à la main.
C'est du clustering non supervisé avec l'algorithme K-Means de scikit-learn.

Chaîne de traitement :
1. On charge les données (Axe 0).
2. StandardScaler : on met toutes les colonnes à la même échelle (sinon l'âge
   qui va jusqu'à 60 écraserait le rythme qui va jusqu'à 100... l'inverse en fait,
   mais l'idée est que les unités différentes faussent la distance). Standardiser
   = chaque variable a moyenne 0 et écart-type 1.
3. KMeans : trouve NB_CLUSTERS groupes en minimisant la distance intra-groupe.
4. On DONNE UN SENS à chaque cluster en regardant son score moyen, puis on lui
   colle une étiquette lisible.
5. On sauvegarde le modèle (joblib) pour pouvoir classer un nouvel apprenant
   plus tard sans tout ré-entraîner.
"""

import joblib
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

from config import (FEATURES, FICHIER_MODELE_KMEANS, FICHIER_SCALER,
                    NB_CLUSTERS, SEED)
from services.dataset import charger_dataset

# Étiquettes lisibles attribuées aux clusters, du plus faible au plus fort score.
# L'ordre est important : on trie les clusters par score moyen croissant.
ETIQUETTES_PAR_RANG = [
    "En difficulté",     # score le plus bas
    "En progression",
    "Autonome",
    "Performant",        # score le plus haut
]


def entrainer(df=None):
    """Entraîne le scaler + KMeans et renvoie (df annoté, modele, scaler, mapping).

    `mapping` associe chaque numéro de cluster brut à une étiquette lisible.
    """
    if df is None:
        df = charger_dataset()

    X = df[FEATURES].values

    # 1) Standardisation
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    # 2) Clustering
    kmeans = KMeans(n_clusters=NB_CLUSTERS, random_state=SEED, n_init=10)
    clusters = kmeans.fit_predict(X_scaled)
    df = df.copy()
    df["cluster"] = clusters

    # 3) Donner du sens : trier les clusters par score moyen croissant
    score_moyen = df.groupby("cluster")["score"].mean().sort_values()
    mapping = {}
    for rang, cluster_id in enumerate(score_moyen.index):
        etiquette = ETIQUETTES_PAR_RANG[min(rang, len(ETIQUETTES_PAR_RANG) - 1)]
        mapping[int(cluster_id)] = etiquette
    df["profil"] = df["cluster"].map(mapping)

    # 4) Persister modèle + scaler + mapping
    joblib.dump(kmeans, FICHIER_MODELE_KMEANS)
    joblib.dump(scaler, FICHIER_SCALER)
    joblib.dump(mapping, FICHIER_MODELE_KMEANS.with_suffix(".mapping.joblib"))

    return df, kmeans, scaler, mapping


def _charger_ou_entrainer():
    """Charge le modèle depuis le disque, ou l'entraîne si absent."""
    fichier_mapping = FICHIER_MODELE_KMEANS.with_suffix(".mapping.joblib")
    if FICHIER_MODELE_KMEANS.exists() and FICHIER_SCALER.exists() and fichier_mapping.exists():
        kmeans = joblib.load(FICHIER_MODELE_KMEANS)
        scaler = joblib.load(FICHIER_SCALER)
        mapping = joblib.load(fichier_mapping)
        return kmeans, scaler, mapping
    _, kmeans, scaler, mapping = entrainer()
    return kmeans, scaler, mapping


def predire_profil(apprenant: dict):
    """Classe UN apprenant (dict avec les clés de FEATURES) dans un profil type.

    Renvoie un dict : {cluster, profil, ...}. C'est ce qu'appelle l'API.
    """
    kmeans, scaler, mapping = _charger_ou_entrainer()

    # On reconstruit le vecteur dans le bon ordre de colonnes
    vecteur = np.array([[apprenant[f] for f in FEATURES]], dtype=float)
    vecteur_scaled = scaler.transform(vecteur)
    cluster = int(kmeans.predict(vecteur_scaled)[0])

    return {
        "cluster": cluster,
        "profil": mapping.get(cluster, "Inconnu"),
    }


def resume_segments():
    """Renvoie un tableau récapitulatif des profils (pour l'endpoint d'analyse)."""
    df, _, _, _ = entrainer()
    resume = (
        df.groupby("profil")
        .agg(
            effectif=("id", "count"),
            score_moyen=("score", "mean"),
            engagement_moyen=("engagement", "mean"),
            rythme_moyen=("rythme", "mean"),
        )
        .round(1)
        .sort_values("score_moyen")
        .reset_index()
    )
    return resume.to_dict(orient="records")


if __name__ == "__main__":
    df, _, _, mapping = entrainer()
    print("Mapping clusters -> profils :", mapping)
    print(pd.DataFrame(resume_segments()))
