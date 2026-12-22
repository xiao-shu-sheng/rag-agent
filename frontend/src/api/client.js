import axios from "axios";

import { installAuthInterceptors } from "./auth-interceptors";

const baseURL = import.meta.env.VITE_API_BASE_URL || "/api";
const apiClient = axios.create({
  baseURL,
  timeout: 10000,
});

installAuthInterceptors(
  apiClient,
  async (refreshToken) => {
    const { data } = await axios.post(`${baseURL}/auth/refresh`, {
      refresh_token: refreshToken,
    });
    return data;
  },
  () => window.dispatchEvent(new Event("auth:unauthorized")),
);

export default apiClient;
