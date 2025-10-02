import axios from 'axios';
import type { AxiosError, AxiosResponse, InternalAxiosRequestConfig } from 'axios';

const DEFAULT_BASE_URL = 'http://localhost:8000/api/';
const baseURL = (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? DEFAULT_BASE_URL;

const api = axios.create({
  baseURL,
  headers: {
    'Content-Type': 'application/json',
  },
});

const storage = typeof window !== 'undefined' ? window.localStorage : null;

let accessToken: string | null = storage?.getItem('accessToken') ?? null;
let refreshToken: string | null = storage?.getItem('refreshToken') ?? null;
let refreshRequest: Promise<string> | null = null;

export interface Tokens {
  access: string;
  refresh: string;
}

export function setAuthTokens(tokens: Tokens): void {
  accessToken = tokens.access;
  refreshToken = tokens.refresh;
  storage?.setItem('accessToken', tokens.access);
  storage?.setItem('refreshToken', tokens.refresh);
}

export function clearAuthTokens(): void {
  accessToken = null;
  refreshToken = null;
  storage?.removeItem('accessToken');
  storage?.removeItem('refreshToken');
}

async function refreshAccessToken(): Promise<string> {
  if (!refreshToken) {
    throw new Error('Missing refresh token');
  }
  if (!refreshRequest) {
    refreshRequest = axios
      .post(`${baseURL}token/refresh/`, { refresh: refreshToken })
      .then((response: AxiosResponse<{ access: string }>) => {
        const newAccess = response.data.access;
        accessToken = newAccess;
        storage?.setItem('accessToken', newAccess);
        return newAccess;
      })
      .finally(() => {
        refreshRequest = null;
      });
  }
  return refreshRequest;
}

api.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  if (accessToken) {
    config.headers.set('Authorization', `Bearer ${accessToken}`);
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const status = error.response?.status;
    const originalRequest = error.config;
    if (status === 401 && refreshToken && originalRequest && !originalRequest.headers?.['x-refresh-attempted']) {
      try {
        const newAccess = await refreshAccessToken();
        if (originalRequest.headers) {
          (originalRequest.headers as Record<string, any>)['x-refresh-attempted'] = '1';
          (originalRequest.headers as Record<string, any>).Authorization = `Bearer ${newAccess}`;
        } else {
          originalRequest.headers = {
            Authorization: `Bearer ${newAccess}`,
            'x-refresh-attempted': '1',
          } as typeof originalRequest.headers;
        }
        return api(originalRequest);
      } catch (refreshError) {
        clearAuthTokens();
      }
    }
    return Promise.reject(error);
  },
);

export default api;
