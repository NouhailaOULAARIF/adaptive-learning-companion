import { useState } from "react";
import { api } from "../api.js";

// Simule l'adaptation dynamique (Axe 4) à partir d'un historique de scores.
export default function Adaptation() {
  const [scores, setScores] = useState("48, 55, 63");
  const [niveau, setNiveau] = useState("facile");
  const [res, setRes] = useState(null);

  async function evaluer() {
    const hist = scores.split(",").map((s) => Number(s.trim())).filter((n) => !isNaN(n));
    setRes(await api.adaptation(hist, niveau));
  }

  const couleur = {
    accelerer: "#35d0a5", progresser: "#6c8cff", maintenir: "#99a0b8",
    consolider: "#e0b341", remedier: "#ff6b6b", demarrage: "#99a0b8",
  };

  return (
    <>
      <h1>Adaptation dynamique</h1>
      <p className="sub">Le moteur ajuste la difficulté selon la performance récente.</p>

      <div className="card">
        <div className="grid">
          <div>
            <label>Historique des scores (du plus ancien au plus récent)</label>
            <input value={scores} onChange={(e) => setScores(e.target.value)} />
          </div>
          <div>
            <label>Niveau actuel</label>
            <select value={niveau} onChange={(e) => setNiveau(e.target.value)}>
              <option>facile</option><option>moyen</option><option>avance</option>
            </select>
          </div>
        </div>
        <button className="primaire" onClick={evaluer}>Évaluer l'adaptation</button>
      </div>

      {res && (
        <div className="card">
          <span className="pill" style={{ color: couleur[res.decision] || "#fff" }}>
            {res.decision}
          </span>
          <h2 style={{ margin: "12px 0 8px" }}>
            {res.niveau_actuel} → {res.niveau_recommande}
          </h2>
          <p>{res.message}</p>
          {res.moyenne != null && (
            <div className="muted">Moyenne : {res.moyenne}/100 · Tendance : {res.tendance}</div>
          )}
        </div>
      )}
    </>
  );
}
