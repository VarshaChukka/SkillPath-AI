const API_BASE = (import.meta.env.VITE_API_URL || (import.meta.env.PROD ? "" : "http://127.0.0.1:8000")).replace(/\/$/, "");

async function request(path, options = {}) {
  const token = localStorage.getItem("skillpath_token");
  const headers = {
    "Content-Type": "application/json",
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...(options.headers || {}),
  };
  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({ detail: "Request failed" }));
    throw new Error(Array.isArray(body.detail) ? body.detail.map(item => item.msg || "Invalid input").join("; ") : typeof body.detail === "string" ? body.detail : "Request failed");
  }
  return response.json();
}

export const api = {
  removeSkill: skill => request(`/api/learner/skills/${encodeURIComponent(skill)}`, {method:"DELETE"}),
  skillCatalog: () => request('/api/skill-catalog'),
  quizzes: () => request('/api/quizzes'),
  quiz: skill => request(`/api/quizzes/${encodeURIComponent(skill)}`),
  grade: (skill,answers) => request(`/api/quizzes/${encodeURIComponent(skill)}`, {method:'POST',body:JSON.stringify({answers})}),
  health: () => request("/api/health"),
  jobs: (search = "") => request(`/api/jobs?search=${encodeURIComponent(search)}`),
  gap: (payload) => request("/api/skill-gap", { method: "POST", body: JSON.stringify(payload) }),
  recommendations: (payload) => request("/api/recommendations", { method: "POST", body: JSON.stringify(payload) }),
  login: (payload) => request("/api/auth/login", { method: "POST", body: JSON.stringify(payload) }),
  register: (payload) => request("/api/auth/register", { method: "POST", body: JSON.stringify(payload) }),
  learnerProfile: (payload) => payload
    ? request("/api/learner/profile", { method: "PATCH", body: JSON.stringify(payload) })
    : request("/api/learner/profile"),
  learnerSkills: (payload) => payload
    ? request("/api/learner/skills", { method: "PUT", body: JSON.stringify(payload) })
    : request("/api/learner/skills"),
  courses: (search = "") => request(`/api/courses?search=${encodeURIComponent(search)}`),
  graph: (limit = 20) => request(`/api/knowledge-graph?limit=${limit}`),
  evaluations: () => request("/api/evaluation-results"),
  progress: () => request("/api/progress"),
  roadmaps: () => request("/api/roadmaps"),
  createRoadmap: (payload) => request("/api/roadmaps", { method: "POST", body: JSON.stringify(payload) }),
  submitAssessment: (scores) => request("/api/assessments/submit", { method: "POST", body: JSON.stringify({ scores }) }),
  completeCourse: (courseId) => request("/api/courses/complete", { method: "POST", body: JSON.stringify({ course_id: courseId }) }),
  analyzeResume: async (file) => {
    const token = localStorage.getItem("skillpath_token");
    const form = new FormData();
    form.append("file", file);
    const response = await fetch(`${API_BASE}/api/resumes/analyze`, {
      method: "POST",
      headers: token ? { Authorization: `Bearer ${token}` } : {},
      body: form,
    });
    if (!response.ok) {
      const body = await response.json().catch(() => ({ detail: "Request failed" }));
      throw new Error(Array.isArray(body.detail) ? body.detail.map(item => item.msg || "Invalid input").join("; ") : typeof body.detail === "string" ? body.detail : "Request failed");
    }
    return response.json();
  },
  confirmResumeSkill: (payload) => request("/api/resumes/confirm", {
    method: "POST",
    body: JSON.stringify(payload),
  }),
};
