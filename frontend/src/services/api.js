// api.js
// ------
// Thin wrapper around the FastAPI backend's REST endpoints.
// All requests go to /api/* which vite.config.js proxies to
// http://localhost:8000 during development (see the `proxy` block
// there) — this avoids CORS headaches and hardcoded URLs in components.

const BASE = "/api";

async function handleResponse(res) {
  let data;
  try {
    data = await res.json();
  } catch {
    data = null;
  }
  if (!res.ok) {
    const message = data?.detail || `Request failed with status ${res.status}`;
    throw new Error(message);
  }
  return data;
}

export async function checkHealth() {
  const res = await fetch(`${BASE}/health`);
  return handleResponse(res);
}

export async function uploadDocument(file) {
  const formData = new FormData();
  formData.append("file", file);
  const res = await fetch(`${BASE}/upload`, {
    method: "POST",
    body: formData,
  });
  return handleResponse(res);
}

export async function ingestDocument(filename) {
  const res = await fetch(`${BASE}/ingest`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ filename }),
  });
  return handleResponse(res);
}

export async function listDocuments() {
  const res = await fetch(`${BASE}/documents`);
  return handleResponse(res);
}

export async function deleteDocument(filename) {
  const res = await fetch(`${BASE}/documents/${encodeURIComponent(filename)}`, {
    method: "DELETE",
  });
  return handleResponse(res);
}

export async function sendChatMessage(query, topK, conversationId) {
  const res = await fetch(`${BASE}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query, top_k: topK ?? null, conversation_id: conversationId ?? null }),
  });
  return handleResponse(res);
}
