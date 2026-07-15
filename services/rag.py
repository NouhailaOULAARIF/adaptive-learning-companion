"""
services/rag.py — AXE 3 : Companion conversationnel (architecture RAG).

Intention architecturale
-------------------------
RAG = Retrieval-Augmented Generation. Au lieu de laisser un modèle "inventer"
une réponse, on procède en deux temps :

1. RETRIEVAL (récupération) : on cherche dans une base de connaissances les
   passages les plus proches de la question de l'apprenant.
2. GENERATION (génération) : on compose une réponse APPUYÉE sur ces passages,
   en citant la source. La réponse reste donc ancrée dans des faits contrôlés.

Version autonome
----------------
Pour rester 100 % local (sans clé API ni modèle lourd), on remplace :
- les embeddings neuronaux par une vectorisation **TF-IDF** (scikit-learn),
- la similarité par la **similarité cosinus**,
- le grand modèle de langage par une **génération par gabarit** qui reformule
  les passages récupérés.

L'ARCHITECTURE est exactement celle d'un vrai RAG : pour passer en production,
on remplacerait `Recuperateur` par un vrai vector store (FAISS/Chroma) et la
génération par un appel LLM — le reste du code ne bougerait pas. C'est l'intérêt
d'avoir des composants bien séparés.
"""

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# --- Base de connaissances pédagogique (le "corpus" que l'on récupère) ---
# Chaque document a un titre, un thème et un contenu.
CORPUS = [
    {
        "titre": "Qu'est-ce qu'une variable ?",
        "theme": "bases_python",
        "texte": (
            "Une variable est un nom qui pointe vers une valeur en mémoire. "
            "En Python on écrit par exemple age = 22. On peut ensuite réutiliser "
            "age partout. Le type (entier, texte, liste) est déduit automatiquement."
        ),
    },
    {
        "titre": "À quoi sert une boucle ?",
        "theme": "bases_python",
        "texte": (
            "Une boucle répète des instructions. La boucle for parcourt une "
            "collection (liste, plage de nombres) et exécute le même bloc pour "
            "chaque élément, ce qui évite de copier-coller du code."
        ),
    },
    {
        "titre": "C'est quoi un DataFrame pandas ?",
        "theme": "pandas",
        "texte": (
            "Un DataFrame est un tableau de données avec des lignes et des "
            "colonnes nommées, comme une feuille Excel. Pandas permet de filtrer, "
            "grouper et agréger ces données en quelques lignes de code."
        ),
    },
    {
        "titre": "Pourquoi standardiser les données ?",
        "theme": "machine_learning",
        "texte": (
            "Standardiser met toutes les variables à la même échelle (moyenne 0, "
            "écart-type 1). Sans cela, une variable aux grandes valeurs domine le "
            "calcul des distances et fausse des algorithmes comme K-Means."
        ),
    },
    {
        "titre": "Qu'est-ce que le clustering K-Means ?",
        "theme": "machine_learning",
        "texte": (
            "K-Means regroupe des individus en K groupes en minimisant la distance "
            "de chacun au centre de son groupe. C'est non supervisé : on ne fournit "
            "pas d'étiquettes, l'algorithme découvre lui-même les regroupements."
        ),
    },
    {
        "titre": "Différence entre moyenne et médiane",
        "theme": "statistiques",
        "texte": (
            "La moyenne additionne toutes les valeurs et divise par leur nombre. "
            "La médiane est la valeur centrale une fois les données triées. La "
            "médiane résiste mieux aux valeurs extrêmes que la moyenne."
        ),
    },
    {
        "titre": "Comment progresser plus vite ?",
        "theme": "methodo",
        "texte": (
            "Pour progresser, alterne théorie courte et pratique immédiate, "
            "révise à intervalles espacés, et augmente la difficulté seulement "
            "quand tu réussis régulièrement les exercices du niveau actuel."
        ),
    },
]


class Companion:
    """Companion conversationnel basé sur le RAG.

    On construit l'index TF-IDF une fois, puis on répond à chaque question.
    """

    def __init__(self, corpus=CORPUS):
        self.corpus = corpus
        self.textes = [d["titre"] + ". " + d["texte"] for d in corpus]
        # Le vectoriseur apprend le vocabulaire du corpus
        self.vectoriseur = TfidfVectorizer()
        self.matrice = self.vectoriseur.fit_transform(self.textes)

    def recuperer(self, question, k=2):
        """RETRIEVAL : renvoie les k documents les plus proches de la question."""
        vecteur_q = self.vectoriseur.transform([question])
        similarites = cosine_similarity(vecteur_q, self.matrice)[0]
        # indices triés du plus pertinent au moins pertinent
        meilleurs = similarites.argsort()[::-1][:k]
        resultats = []
        for i in meilleurs:
            resultats.append({
                "titre": self.corpus[i]["titre"],
                "theme": self.corpus[i]["theme"],
                "texte": self.corpus[i]["texte"],
                "score": round(float(similarites[i]), 3),
            })
        return resultats

    def repondre(self, question, k=2):
        """GENERATION : compose une réponse ancrée dans les passages récupérés."""
        sources = self.recuperer(question, k=k)

        # Si rien n'est pertinent (scores nuls), on le dit honnêtement.
        if not sources or sources[0]["score"] == 0.0:
            return {
                "reponse": (
                    "Je n'ai pas trouvé d'information sûre sur ce point dans ma "
                    "base de connaissances. Peux-tu reformuler ou préciser le sujet ?"
                ),
                "sources": [],
            }

        principale = sources[0]
        reponse = (
            f"Voici ce que je peux t'expliquer sur « {principale['titre']} » : "
            f"{principale['texte']}"
        )
        if len(sources) > 1 and sources[1]["score"] > 0:
            reponse += f" Pour aller plus loin : {sources[1]['texte']}"

        return {"reponse": reponse, "sources": sources}


# Instance unique réutilisée par l'API (l'index n'est construit qu'une fois)
COMPANION = Companion()


if __name__ == "__main__":
    for q in ["c'est quoi une variable", "comment marche kmeans",
              "je veux progresser plus vite", "recette de cuisine"]:
        print("\nQ:", q)
        print("R:", COMPANION.repondre(q)["reponse"][:200], "...")
