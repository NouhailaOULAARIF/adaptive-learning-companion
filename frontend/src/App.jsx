import { useEffect, useState } from "react";
import { api } from "./api.js";
import Dashboard from "./pages/Dashboard.jsx";
import Profil from "./pages/Profil.jsx";
import Graphe from "./pages/Graphe.jsx";
import Companion from "./pages/Companion.jsx";
import Adaptation from "./pages/Adaptation.jsx";

const PAGES = [
  { id: "dashboard", label: "Tableau de bord", C: Dashboard },
  { id: "profil", label: "Profil apprenant", C: Profil },
  { id: "graphe", label: "Graphe & reco", C: Graphe },
  { id: "companion", label: "Companion", C: Companion },
  { id: "adaptation", label: "Adaptation", C: Adaptation },
];

export default function App() {
  const [page, setPage] = useState("dashboard");
  const [sante, setSante] = useState(null);

  useEffect(() => {
    api.sante().then(setSante).catch(() => setSante({ erreur: true }));
  }, []);

  const Courante = PAGES.find((p) => p.id === page).C;

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">
          Companion <span>adaptatif</span>
          <div className="muted" style={{ fontWeight: 400, marginTop: 4 }}>
            Personnalisation des parcours
          </div>
        </div>
        {PAGES.map((p) => (
          <button
            key={p.id}
            className={"nav-item" + (p.id === page ? " actif" : "")}
            onClick={() => setPage(p.id)}
          >
            {p.label}
          </button>
        ))}
        <div className="badge-int">
          {sante && !sante.erreur ? (
            <>
              Intégrations<br />
              Graphe : <b>{sante.integrations.neo4j}</b>
              <br />
              LLM : <b>{sante.integrations.llm}</b>
            </>
          ) : (
            <span>API hors ligne — lancez uvicorn</span>
          )}
        </div>
      </aside>
      <main className="content">
        <Courante />
      </main>
    </div>
  );
}
