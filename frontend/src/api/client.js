const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000').replace(/\/$/, '');
const REQUEST_TIMEOUT_MS = 15000;

export class ApiError extends Error {
  constructor(message, status = null) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

async function readError(response) {
  try {
    const body = await response.json();
    return body.detail || body.message || `Erreur API (${response.status})`;
  } catch {
    return `Erreur API (${response.status})`;
  }
}

async function request(path, options = {}) {
  let response;
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);
  try {
    response = await fetch(`${API_BASE_URL}${path}`, { ...options, signal: controller.signal });
  } catch (error) {
    if (error?.name === 'AbortError') {
      throw new ApiError(`L’API ETICS (${API_BASE_URL}) n’a pas répondu après ${REQUEST_TIMEOUT_MS / 1000} secondes. Vérifiez que FastAPI est démarré.`);
    }
    const detail = error instanceof Error ? ` Détail navigateur : ${error.message}.` : '';
    throw new ApiError(`Impossible de joindre l’API ETICS (${API_BASE_URL}). Vérifiez que FastAPI est démarré et que CORS autorise cette origine.${detail}`);
  } finally {
    clearTimeout(timeout);
  }
  if (!response.ok) throw new ApiError(await readError(response), response.status);
  try {
    return await response.json();
  } catch {
    throw new ApiError('La réponse de l’API est vide ou ne contient pas un JSON valide.', response.status);
  }
}

export function getApiHealth() {
  return request('/health');
}

export function uploadCp(file) {
  const form = new FormData();
  form.append('file', file);
  return request('/api/v1/cp', { method: 'POST', body: form });
}

export function associateCg(cpId, cgId) {
  return request(`/api/v1/cp/${encodeURIComponent(cpId)}/cg`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ cg_id: cgId }),
  });
}

export async function getReport(reportId) {
  const report = await request(`/api/v1/rapport/${encodeURIComponent(reportId)}`);
  const valid = report && Number.isFinite(report.score_moyen_clauses)
    && Number.isInteger(report.nb_clauses_totales)
    && Number.isInteger(report.nb_clauses_prioritaires)
    && typeof report.niveau_risque_global === 'string'
    && Array.isArray(report.top_clauses)
    && Array.isArray(report.limites);
  if (!valid) throw new ApiError('Le rapport retourné par l’API ne respecte pas le format attendu.');
  return report;
}

export function getAnalytics() {
  return request('/api/v1/stats/analytics');
}

export function sendChatQuestion(cpId, question) {
  return request('/api/v1/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ cp_id: cpId, question }),
  });
}
