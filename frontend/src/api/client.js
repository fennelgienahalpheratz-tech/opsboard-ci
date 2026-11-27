import axios from "axios";

// Read from a build-time env var so the same frontend image can point
// at different backend URLs per environment (dev/staging/prod) without
// a rebuild — set via ConfigMap-injected env at container start.
// See k8s/frontend-deployment.yaml.
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

const client = axios.create({ baseURL: API_BASE_URL });

client.interceptors.request.use((config) => {
  const token = localStorage.getItem("opsboard_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

client.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem("opsboard_token");
      window.location.href = "/login";
    }
    return Promise.reject(error);
  }
);

export default client;
