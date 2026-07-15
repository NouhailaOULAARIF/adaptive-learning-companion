import { useState } from "react";
import { api } from "../api.js";

// Saisie d'un apprenant -> segmentation en direct (Axe 1).
const CHAMPS = [
  ["prenom", "Prénom", "text", "Sarah"],
  ["age", "Âge", "number", 22],
  ["rythme", "Rythme (0-100)", "number", 40],
  ["engagement", "Engagement (0-100)", "number", 45],
  ["score", "Score (0-100)", "number", 42],
  ["temps_session", "Temps/session (min)", "number", 50],
  ["taux_completion", "Taux complétion (0-100)", "number", 40],
];

export default function Profil() {
  const [form, setForm] = useState(
    Object.fromEntries(CHAMPS.map(([k, , , v]) => [k, v]))
  );
  const [res, setRes] = useState(null);
  const [err, setErr] = useState(null);

  const maj = (k, v) => setForm({ ...form, [k]: v });

  async function envoyer() {
    setErr(null);
    try {
      const corps = { ...form };
      CHAMPS.forEach(([k, , t]) => { if (t === "number") corps[k] = Number(corps[k]); });
      setRes(await api.segmenter(corps));
    } catch (e) { setErr(e.message); }
  }

  return (
    <>
      <h1>Profil apprenant</h1>
      <p className="sub">Renseignez un apprenant : le moteur le classe dans un profil type.</p>

      <div className="card">
        <div className="grid">
          {CHAMPS.map(([k, label, type]) => (
            <div key={k}>
              <label>{label}</label>
              <input type={type} value={form[k]} onChange={(e) => maj(k, e.target.value)} />
            </div>
          ))}
        </div>
        <button className="primaire" onClick={envoyer}>Analyser le profil</button>
      </div>

      {err && <div className="card">Erreur : {err}</div>}

      {res && (
        <div className="card">
          <div className="muted">Résultat pour {res.prenom}</div>
          <h2 style={{ margin: "8px 0" }}>
            <span className="pill">{res.profil}</span>
          </h2>
          <div className="muted">Segment n° {res.cluster}</div>
        </div>
      )}
    </>
  );
}
