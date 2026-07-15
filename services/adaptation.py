"""
services/adaptation.py — AXE 4 : Adaptation dynamique du parcours.

Intention architecturale
-------------------------
Les axes précédents donnent une photo à un instant T. Ici on gère le TEMPS :
au fur et à mesure que l'apprenant réussit (ou échoue) des activités, le système
ajuste automatiquement la difficulté et le rythme. C'est le cœur "adaptatif".

Principe : une petite machine à décision fondée sur des règles pédagogiques.
- On regarde la PERFORMANCE RÉCENTE (moyenne des derniers scores).
- On regarde la TENDANCE (est-ce que ça monte ou ça descend ?).
- On en déduit une action : monter en difficulté, consolider, ou remédier.

On expose aussi une fonction qui, à partir d'un historique, met à jour le niveau
recommandé — de façon à ce que l'Axe 2 (reco hybride) serve ensuite le bon
contenu. Les axes communiquent ainsi entre eux.
"""

from statistics import mean

# Seuils pédagogiques (ajustables). Score sur 100.
SEUIL_REUSSITE = 75     # au-dessus : l'apprenant maîtrise, on peut accélérer
SEUIL_DIFFICULTE = 45   # en dessous : l'apprenant décroche, il faut remédier

NIVEAUX = ["facile", "moyen", "avance"]


def _tendance(historique):
    """Compare la première moitié et la seconde moitié de l'historique.

    Renvoie 'hausse', 'baisse' ou 'stable'. Sert à détecter une dynamique,
    pas seulement un niveau moyen.
    """
    if len(historique) < 2:
        return "stable"
    milieu = len(historique) // 2
    debut = mean(historique[:milieu]) if milieu else historique[0]
    fin = mean(historique[milieu:])
    if fin - debut > 5:
        return "hausse"
    if debut - fin > 5:
        return "baisse"
    return "stable"


def _ajuster_niveau(niveau_actuel, sens):
    """Monte ou descend d'un cran dans NIVEAUX sans sortir des bornes."""
    i = NIVEAUX.index(niveau_actuel) if niveau_actuel in NIVEAUX else 1
    if sens == "monter":
        i = min(i + 1, len(NIVEAUX) - 1)
    elif sens == "descendre":
        i = max(i - 1, 0)
    return NIVEAUX[i]


def adapter(historique_scores, niveau_actuel="moyen"):
    """Décide de l'adaptation à partir de l'historique des scores.

    `historique_scores` : liste de scores récents (du plus ancien au plus récent).
    Renvoie un plan d'action structuré que l'API peut retourner tel quel.
    """
    if not historique_scores:
        return {
            "niveau_actuel": niveau_actuel,
            "niveau_recommande": niveau_actuel,
            "decision": "demarrage",
            "message": "Pas encore assez d'activité : on démarre au niveau actuel.",
        }

    moyenne = mean(historique_scores)
    tendance = _tendance(historique_scores)

    # --- Règles de décision ---
    if moyenne >= SEUIL_REUSSITE:
        # L'apprenant réussit bien : on monte en difficulté.
        niveau = _ajuster_niveau(niveau_actuel, "monter")
        decision = "accelerer"
        message = (
            f"Excellente maîtrise (moyenne {moyenne:.0f}/100). On passe au "
            f"niveau « {niveau} » pour maintenir le défi."
        )
    elif moyenne < SEUIL_DIFFICULTE:
        # L'apprenant décroche : on redescend et on propose de la remédiation.
        niveau = _ajuster_niveau(niveau_actuel, "descendre")
        decision = "remedier"
        message = (
            f"Difficultés détectées (moyenne {moyenne:.0f}/100). On revient au "
            f"niveau « {niveau} » et on renforce les bases avant de continuer."
        )
    else:
        # Zone intermédiaire : la tendance tranche.
        if tendance == "hausse":
            niveau = _ajuster_niveau(niveau_actuel, "monter")
            decision = "progresser"
            message = (
                f"Progression régulière (moyenne {moyenne:.0f}/100, en hausse). "
                f"On tente le niveau « {niveau} »."
            )
        elif tendance == "baisse":
            niveau = niveau_actuel
            decision = "consolider"
            message = (
                f"Résultats en baisse (moyenne {moyenne:.0f}/100). On reste au "
                f"niveau « {niveau} » et on consolide avant d'avancer."
            )
        else:
            niveau = niveau_actuel
            decision = "maintenir"
            message = (
                f"Niveau stable (moyenne {moyenne:.0f}/100). On poursuit au "
                f"niveau « {niveau} »."
            )

    return {
        "niveau_actuel": niveau_actuel,
        "niveau_recommande": niveau,
        "decision": decision,
        "moyenne": round(moyenne, 1),
        "tendance": tendance,
        "message": message,
    }


if __name__ == "__main__":
    for h in ([80, 85, 90], [30, 35, 40], [50, 55, 62], [70, 60, 50]):
        print(h, "->", adapter(h, "moyen")["message"])
