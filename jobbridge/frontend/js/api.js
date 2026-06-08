/**
 * api.js – Centralised API client
 * Wraps every backend endpoint with consistent error handling and auth header injection.
 */

const API_BASE = "http://localhost:5000/api/v1";

// ── Token management ──────────────────────────────────────────────────────────

const Auth = {
  getAccess()  { return localStorage.getItem("jb_access");  },
  getRefresh() { return localStorage.getItem("jb_refresh"); },
  getRole()    { return localStorage.getItem("jb_role");    },
  getUserId()  { return localStorage.getItem("jb_user_id"); },

  save(data) {
    localStorage.setItem("jb_access",  data.access_token);
    localStorage.setItem("jb_refresh", data.refresh_token);
    localStorage.setItem("jb_role",    data.role);
    localStorage.setItem("jb_user_id", data.user_id);
  },

  clear() {
    ["jb_access","jb_refresh","jb_role","jb_user_id"].forEach(k => localStorage.removeItem(k));
  },

  isLoggedIn() { return !!this.getAccess(); },
};


// ── Core fetch wrapper ────────────────────────────────────────────────────────

/**
 * request(method, path, body?, requiresAuth?)
 * Returns { ok, data, message, errors }.
 * Handles 401 token expiry with a single silent refresh attempt.
 */
async function request(method, path, body = null, auth = true, isRetry = false) {
  const headers = { "Content-Type": "application/json" };
  if (auth && Auth.getAccess()) {
    headers["Authorization"] = `Bearer ${Auth.getAccess()}`;
  }

  const opts = { method, headers };
  if (body) opts.body = JSON.stringify(body);

  let res;
  try {
    res = await fetch(`${API_BASE}${path}`, opts);
  } catch (e) {
    return { ok: false, message: "Network error – is the server running?" };
  }

  // Token expired → attempt one silent refresh then retry
  if (res.status === 401 && auth && !isRetry) {
    const refreshed = await refreshAccessToken();
    if (refreshed) return request(method, path, body, auth, true);
    Auth.clear();
    updateNavForLogout();
    return { ok: false, message: "Session expired. Please log in again." };
  }

  const json = await res.json().catch(() => ({}));
  return { ok: res.ok, ...json, httpStatus: res.status };
}

async function refreshAccessToken() {
  const token = Auth.getRefresh();
  if (!token) return false;
  try {
    const res = await fetch(`${API_BASE}/auth/refresh`, {
      method:  "POST",
      headers: {
        "Content-Type":  "application/json",
        "Authorization": `Bearer ${token}`,
      },
    });
    if (!res.ok) return false;
    const json = await res.json();
    localStorage.setItem("jb_access", json.data.access_token);
    return true;
  } catch { return false; }
}

// Shortcuts
const api = {
  get:    (path, auth = true) => request("GET",    path, null, auth),
  post:   (path, body, auth = true) => request("POST",   path, body, auth),
  put:    (path, body, auth = true) => request("PUT",    path, body, auth),
  delete: (path, auth = true) => request("DELETE", path, null, auth),
};


// ── Auth API ──────────────────────────────────────────────────────────────────

const AuthAPI = {
  register: (payload)  => api.post("/auth/register", payload, false),
  login:    (payload)  => api.post("/auth/login",    payload, false),
  logout:   ()         => api.post("/auth/logout",   null,    true),
  me:       ()         => api.get("/auth/me"),
};


// ── Jobs API ──────────────────────────────────────────────────────────────────

const JobsAPI = {
  list:   (params = {}) => api.get("/jobs?" + new URLSearchParams(params), false),
  get:    (id)          => api.get(`/jobs/${id}`, false),
  create: (payload)     => api.post("/jobs", payload),
  update: (id, payload) => api.put(`/jobs/${id}`, payload),
  delete: (id)          => api.delete(`/jobs/${id}`),
  mine:   (params = {}) => api.get("/jobs/mine?" + new URLSearchParams(params)),
};


// ── Applications API ──────────────────────────────────────────────────────────

const ApplicationsAPI = {
  submit:        (payload)        => api.post("/applications", payload),
  mine:          (params = {})    => api.get("/applications/mine?" + new URLSearchParams(params)),
  forJob:        (jobId, p = {})  => api.get(`/applications/job/${jobId}?` + new URLSearchParams(p)),
  get:           (id)             => api.get(`/applications/${id}`),
  updateStatus:  (id, payload)    => api.put(`/applications/${id}/status`, payload),
  withdraw:      (id)             => api.put(`/applications/${id}/withdraw`, {}),
};


// ── Profiles API ──────────────────────────────────────────────────────────────

const ProfilesAPI = {
  getEmployer:    (id)      => api.get(`/profiles/employer/${id}`, false),
  updateEmployer: (payload) => api.put("/profiles/employer", payload),
  getEmployee:    (id)      => api.get(`/profiles/employee/${id}`),
  updateEmployee: (payload) => api.put("/profiles/employee", payload),
  listEmployees:  (params)  => api.get("/profiles/employees?" + new URLSearchParams(params)),
};


// ── Verification API ──────────────────────────────────────────────────────────

const VerificationAPI = {
  submit:     (payload)           => api.post("/verification/submit", payload),
  myRequests: ()                  => api.get("/verification/my-requests"),
  list:       (params = {})       => api.get("/verification/requests?" + new URLSearchParams(params)),
  review:     (id, payload)       => api.put(`/verification/requests/${id}/review`, payload),
};


// ── Notifications API ─────────────────────────────────────────────────────────

const NotificationsAPI = {
  list:       (params = {}) => api.get("/notifications?" + new URLSearchParams(params)),
  markRead:   (id)          => api.put(`/notifications/${id}/read`, {}),
  markAllRead:()            => api.put("/notifications/read-all", {}),
};


// ── Admin API ─────────────────────────────────────────────────────────────────

const AdminAPI = {
  stats:       ()           => api.get("/admin/stats"),
  users:       (params = {})=> api.get("/admin/users?" + new URLSearchParams(params)),
  toggleUser:  (id)         => api.put(`/admin/users/${id}/toggle`, {}),
};
