import { useEffect, useState } from "react";
import { api } from "../api.js";

// Visualise le graphe de connaissances + recommandation hybride (Axe 2).
const PROFILS = ["En difficulté", "En progression", "Autonome", "Performant"];

// Calcule un niveau (profondeur) par concept pour un affichage en colonnes.
function calculerNiveaux(noeuds, aretes) {
  const succ = {}, indeg = {};
  noeuds.forEach((n) => { succ[n.id] = []; indeg[n.id] = 0; });
  aretes.forEach((e) => { succ[e.source].push(e.target); indeg[e.target]++; });
  const niveau = {};
  const file = noeuds.filter((n) => indeg[n.id] === 0).map((n) => n.id);
  file.forEach((id) => (niveau[id] = 0));
  while (file.length) {
    const id = file.shift();
    succ[id].forEach((t) => {
      niveau[t] = Math.max(niveau[t] ?? 0, niveau[id] + 1);
      if (--indeg[t] === 0) file.push(t);
    });
  }
  return niveau;
}

export default function Graphe() {
  const [data, setData] = useState(null);
  const [profil, setProfil] = useState("Performant");
  const [maitrises, setMaitrises] = useState("bases_python");
  const [reco, setReco] = useState(null);

  useEffect(() => { api.graphe().then(setData).catch(() => {}); }, []);

  async function recommander() {
    const concepts = maitrises.split(",").map((s) => s.trim()).filter(Boolean);
    setReco(await api.reco(profil, concepts));
  }

  let positions = {}, largeur = 800, hauteur = 360;
  if (data) {
    const niveaux = calculerNiveaux(data.noeuds, data.aretes);
    const parNiveau = {};
    data.noeuds.forEach((n) => {
      const l = niveaux[n.id] ?? 0;
      (parNiveau[l] = parNiveau[l] || []).push(n.id);
    });
    const nbCol = Math.max(...Object.keys(parNiveau).map(Number)) + 1;
    largeur = Math.max(700, nbCol * 190);
    Object.entries(parNiveau).forEach(([l, ids]) => {
      ids.forEach((id, i) => {
        positions[id] = {
          x: 90 + Number(l) * 175,
          y: 50 + i * (280 / Math.max(1, ids.length - 0)) + (ids.length === 1 ? 120 : 0),
        };
      });
    });
  }

  return (
    <>
      <h1>Graphe de connaissances & recommandation</h1>
      <p className="sub">
        Chaque flèche « A → B » signifie « A est un prérequis de B ».
        {data && <> Moteur actif : <b>{data.backend}</b>.</>}
      </p>

      <div className="card" style={{ overflowX: "auto" }}>
        {data ? (
          <svg width={largeur} height={hauteur}>
            <defs>
              <marker id="fleche" markerWidth="10" markerHeight="10" refX="9" refY="3"
                      orient="auto" markerUnits="strokeWidth">
                <path d="M0,0 L9,3 L0,6 Z" fill="#6c8cff" />
              </marker>
            </defs>
            {data.aretes.map((e, i) => {
              const a = positions[e.source], b = positions[e.target];
              if (!a || !b) return null;
              return (
                <line key={i} x1={a.x + 60} y1={a.y} x2={b.x - 6} y2={b.y}
                      stroke="#3a4570" strokeWidth="1.5"
                      markerEnd="url(#fleche)" />
              );
            })}
            {data.noeuds.map((n) => {
              const p = positions[n.id];
              return (
                <g key={n.id} transform={`translate(${p.x - 60}, ${p.y - 16})`}>
                  <rect width="120" height="32" rx="8" fill="#212740" stroke="#2a3050" />
                  <text x="60" y="20" textAnchor="middle">{n.id}</text>
                </g>
              );
            })}
          </svg>
        ) : (
          <span className="muted">Chargement du graphe… (l'API doit tourner)</span>
        )}
      </div>

      <div className="card">
        <h3 style={{ marginTop: 0 }}>Recommandation hybride</h3>
        <div className="grid">
          <div>
            <label>Profil de l'apprenant</label>
            <select value={profil} onChange={(e) => setProfil(e.target.value)}>
              {PROFILS.map((p) => <option key={p}>{p}</option>)}
            </select>
          </div>
          <div>
            <label>Concepts déjà maîtrisés (séparés par des virgules)</label>
            <input value={maitrises} onChange={(e) => setMaitrises(e.target.value)} />
          </div>
        </div>
        <button className="primaire" onClick={recommander}>Recommander</button>

        {reco && reco.recommandations.map((r) => (
          <div className="reco-item" key={r.concept}>
            <b>{r.concept}</b> <span className="pill niveau">{r.niveau}</span>
            <div>{r.contenu}</div>
            {r.debloque_ensuite.length > 0 && (
              <div className="muted">Débloque ensuite : {r.debloque_ensuite.join(", ")}</div>
            )}
          </div>
        ))}
      </div>
    </>
  );
}
