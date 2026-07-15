"""
main.py — Démonstration hors-ligne du pipeline complet (sans lancer l'API).

But : vérifier d'un coup d'œil que les 4 axes fonctionnent et se combinent.
Lancement :  python main.py
"""

from services import adaptation, knowledge_graph, profiling
from services.dataset import generer_dataset
from services.rag import COMPANION


def titre(t):
    print("\n" + "=" * 60)
    print(t)
    print("=" * 60)


def main():
    # --- Axe 0 : données ---
    titre("AXE 0 — Génération du dataset synthétique")
    df = generer_dataset()
    print(f"{len(df)} apprenants générés. Aperçu :")
    print(df.head(3).to_string(index=False))

    # --- Axe 1 : profilage ---
    titre("AXE 1 — Segmentation des apprenants")
    for seg in profiling.resume_segments():
        print(f"  {seg['profil']:<15} | effectif={seg['effectif']:>3} "
              f"| score moyen={seg['score_moyen']}")

    apprenant = {
        "age": 22, "rythme": 40, "engagement": 45,
        "score": 42, "temps_session": 50, "taux_completion": 40,
    }
    profil = profiling.predire_profil(apprenant)
    print(f"\nNouvel apprenant classé comme : {profil['profil']} (cluster {profil['cluster']})")

    # --- Axe 4 : adaptation (on l'utilise avant l'Axe 2 pour choisir le niveau) ---
    titre("AXE 4 — Adaptation dynamique")
    plan = adaptation.adapter([48, 55, 63], niveau_actuel="facile")
    print(plan["message"])

    # --- Axe 2 : reco hybride ---
    titre("AXE 2 — Recommandation hybride (graphe + profil)")
    recos = knowledge_graph.recommander_hybride(profil["profil"], ["bases_python"])
    for r in recos:
        print(f"  -> {r['concept']} [{r['niveau']}] : {r['contenu']}")
    print("\nParcours conseillé vers machine_learning :")
    print("  " + " -> ".join(
        knowledge_graph.parcours_conseille("machine_learning", ["bases_python"])
    ))

    # --- Axe 3 : companion RAG ---
    titre("AXE 3 — Companion conversationnel (RAG)")
    for q in ["c'est quoi une variable ?", "pourquoi standardiser les données ?"]:
        print(f"\nQ: {q}")
        print("R:", COMPANION.repondre(q)["reponse"])


if __name__ == "__main__":
    main()
