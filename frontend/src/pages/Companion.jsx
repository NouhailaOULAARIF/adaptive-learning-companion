import { useState } from "react";
import { api } from "../api.js";

// Chat avec le companion RAG (Axe 3). Réponses par le vrai LLM si configuré.
export default function Companion() {
  const [messages, setMessages] = useState([
    { role: "bot", texte: "Bonjour ! Pose-moi une question sur ton cours." },
  ]);
  const [saisie, setSaisie] = useState("");
  const [charge, setCharge] = useState(false);

  async function envoyer(e) {
    e.preventDefault();
    const q = saisie.trim();
    if (!q) return;
    setMessages((m) => [...m, { role: "moi", texte: q }]);
    setSaisie("");
    setCharge(true);
    try {
      const r = await api.chat(q);
      setMessages((m) => [...m, { role: "bot", texte: r.reponse, sources: r.sources, moteur: r.moteur }]);
    } catch (err) {
      setMessages((m) => [...m, { role: "bot", texte: "Erreur : " + err.message }]);
    }
    setCharge(false);
  }

  return (
    <>
      <h1>Companion</h1>
      <p className="sub">Assistant pédagogique fondé sur une base de connaissances (RAG).</p>

      <div className="card">
        <div className="chat-log">
          {messages.map((m, i) => (
            <div key={i} className={"msg " + (m.role === "moi" ? "moi" : "bot")}>
              {m.texte}
              {m.sources && m.sources.length > 0 && (
                <span className="src">
                  Sources : {m.sources.map((s) => s.titre).join(" · ")}
                  {m.moteur && ` — moteur : ${m.moteur}`}
                </span>
              )}
            </div>
          ))}
          {charge && <div className="msg bot">…</div>}
        </div>
        <form className="chat-form" onSubmit={envoyer}>
          <input value={saisie} onChange={(e) => setSaisie(e.target.value)}
                 placeholder="Ex : c'est quoi le clustering K-Means ?" />
          <button className="primaire" type="submit">Envoyer</button>
        </form>
      </div>
    </>
  );
}
