// api.js — petit client qui parle au microservice FastAPI.
// Toutes les requêtes passent par /api/v1. La clé d'API (si l'auth est activée)
// est lue dans la variable d'environnement VITE_API_KEY au build.

const BASE = import.meta.env.VITE_API_BASE || "";
const API_KEY = import.meta.env.VITE_API_KEY || "";

async function post(chemin, corps) {
  const r = await fetch(`${BASE}/api/v1${chemin}`, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-API-Key": API_KEY },
    body: JSON.stringify(corps),
  });
  if (!r.ok) throw new Error(`Erreur ${r.status}`);
  return r.json();
}

async function get(chemin) {
  const r = await fetch(`${BASE}/api/v1${chemin}`, {
    headers: { "X-API-Key": API_KEY },
  });
  if (!r.ok) throw new Error(`Erreur ${r.status}`);
  return r.json();
}

export const api = {
  sante: () => fetch(`${BASE}/health`).then((r) => r.json()),
  segments: () => get("/profil/segments"),
  segmenter: (profil) => post("/profil/segment", profil),
  reco: (profil, concepts, k = 3) =>
    post("/graphe/recommandation", { profil, concepts_maitrises: concepts, k }),
  parcours: (objectif, concepts) =>
    post("/graphe/parcours", { objectif, concepts_maitrises: concepts }),
  graphe: () => get("/graphe"),
  chat: (message) => post("/companion/chat", { message }),
  adaptation: (historique_scores, niveau_actuel) =>
    post("/adaptation", { historique_scores, niveau_actuel }),
  pipeline: (corps) => post("/pipeline", corps),
};
