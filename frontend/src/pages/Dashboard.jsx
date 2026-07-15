import { useEffect, useState } from "react";
import { api } from "../api.js";

// Tableau de bord : vue d'ensemble des segments d'apprenants (Axe 1).
export default function Dashboard() {
  const [segments, setSegments] = useState(null);
  const [err, setErr] = useState(null);

  useEffect(() => {
    api.segments().then((d) => setSegments(d.segments)).catch((e) => setErr(e.message));
  }, []);

  const max = segments ? Math.max(...segments.map((s) => s.effectif)) : 1;

  return (
    <>
      <h1>Tableau de bord</h1>
      <p className="sub">Segments d'apprenants découverts automatiquement par clustering.</p>

      {err && <div className="card">Impossible de joindre l'API : {err}</div>}

      {segments && (
        <div className="grid">
          {segments.map((s) => (
            <div className="card" key={s.profil}>
              <span className="pill">{s.profil}</span>
              <h2 style={{ margin: "12px 0 4px" }}>{s.effectif} apprenants</h2>
              <div className="muted">Score moyen : {s.score_moyen}/100</div>
              <div className="muted">Engagement moyen : {s.engagement_moyen}/100</div>
            </div>
          ))}
        </div>
      )}

      {segments && (
        <div className="card">
          <h3 style={{ marginTop: 0 }}>Répartition des effectifs</h3>
          {segments.map((s) => (
            <div className="bar-row" key={s.profil}>
              <div className="bar-label">{s.profil}</div>
              <div className="bar-track">
                <div className="bar-fill" style={{ width: `${(s.effectif / max) * 100}%` }} />
              </div>
              <div className="bar-val">{s.effectif}</div>
            </div>
          ))}
        </div>
      )}
    </>
  );
}
