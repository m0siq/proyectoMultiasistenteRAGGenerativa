/**
 * api.js - API client for the RAG Assistants backend.
 * All requests are proxied through Vite dev server (/api -> localhost:8000).
 */

const BASE_URL = '/api';

async function request(url, options = {}) {
  const response = await fetch(`${BASE_URL}${url}`, {
    headers: {
      'Content-Type': 'application/json',
      ...options.headers,
    },
    ...options,
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Error desconocido' }));
    throw new Error(error.detail || `HTTP ${response.status}`);
  }

  if (response.status === 204) return null;
  return response.json();
}

// --- Assistants ---

export async function createAssistant(data) {
  return request('/assistants', {
    method: 'POST',
    body: JSON.stringify(data),
  });
}

export async function listAssistants() {
  return request('/assistants');
}

export async function getAssistant(id) {
  return request(`/assistants/${id}`);
}

export async function deleteAssistant(id) {
  return request(`/assistants/${id}`, { method: 'DELETE' });
}

// --- Documents ---

export async function uploadDocuments(assistantId, files) {
  const formData = new FormData();
  for (const file of files) {
    formData.append('files', file);
  }

  const response = await fetch(`${BASE_URL}/assistants/${assistantId}/upload`, {
    method: 'POST',
    body: formData,
    // Don't set Content-Type for FormData — browser does it with boundary
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Error desconocido' }));
    throw new Error(error.detail || `HTTP ${response.status}`);
  }

  return response.json();
}

// --- Chat ---

export async function sendMessage(assistantId, message) {
  return request(`/assistants/${assistantId}/chat`, {
    method: 'POST',
    body: JSON.stringify({ message }),
  });
}

export async function getChatHistory(assistantId) {
  return request(`/assistants/${assistantId}/history`);
}

export async function clearChatHistory(assistantId) {
  return request(`/assistants/${assistantId}/history`, { method: 'DELETE' });
}
