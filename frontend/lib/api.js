// Centralized API helper
// Removes scattered fetch() calls with hardcoded URLs

const API_BASE = 'http://localhost:8000';

/**
 * Generic API fetch wrapper with error handling.
 * @param {string} path - API path (e.g., '/api/v1/dashboard/summary')
 * @param {object} options - fetch options
 * @returns {Promise<any>} Parsed JSON response
 */
export async function fetchAPI(path, options = {}) {
  const url = `${API_BASE}${path}`;
  const res = await fetch(url, {
    headers: {
      'Accept': 'application/json',
      ...options.headers,
    },
    ...options,
  });

  if (!res.ok) {
    throw new Error(`API error: ${res.status} ${res.statusText}`);
  }

  return res.json();
}

/**
 * Upload a file to an API endpoint.
 * @param {string} path - API path
 * @param {FormData} formData - FormData with file and other fields
 * @returns {Promise<any>} Parsed JSON response
 */
export async function uploadFile(path, formData) {
  const url = `${API_BASE}${path}`;
  const res = await fetch(url, {
    method: 'POST',
    body: formData,
  });

  if (!res.ok) {
    throw new Error(`Upload failed: ${res.status} ${res.statusText}`);
  }

  return res.json();
}

// Named API functions for clarity
export const api = {
  getDashboardSummary: (coords) => {
    const q = coords && coords.lat && coords.lon ? `?lat=${coords.lat}&lon=${coords.lon}` : '';
    return fetchAPI(`/api/v1/dashboard/summary${q}`);
  },
  getSessions: (limit = 5) => fetchAPI(`/api/v1/history/sessions?limit=${limit}`),
  startSession: () => fetchAPI('/api/v1/predict/start-session', { method: 'POST' }),
  endSession: (id) => fetchAPI(`/api/v1/predict/end-session/${id}`, { method: 'POST' }),
  uploadAudio: (formData) => uploadFile('/api/v1/predict/audio', formData),
  getCoughHistory: (limit = 100) => fetchAPI(`/api/v1/history/coughs?limit=${limit}`),
  getHistoryStats: (days = 7) => fetchAPI(`/api/v1/history/stats?days=${days}`),
  getCurrentEnvironment: (coords) => {
    const q = coords && coords.lat && coords.lon ? `?lat=${coords.lat}&lon=${coords.lon}` : '';
    return fetchAPI(`/api/v1/environment/current${q}`);
  },
  getEnvironmentHistory: (days = 7) => fetchAPI(`/api/v1/environment/history?days=${days}`),
  getCorrelations: () => fetchAPI('/api/v1/environment/correlation'),
};
