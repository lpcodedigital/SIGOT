import type { AuthProvider } from "@refinedev/core";
import { isAxiosError } from "axios";

import { apiClient } from "./lib/api";
import { clearAccessToken, getAccessToken, setAccessToken } from "./lib/tokenStore";

export interface AuthUser {
  email: string;
  role: string;
  organization: {
    slug: string;
    nombre: string;
  };
}

export interface LoginVariables {
  email: string;
  password: string;
}

export interface RegisterVariables {
  token: string;
  password: string;
}

function describeError(error: unknown): string {
  if (isAxiosError(error)) {
    const payload = error.response?.data as { detail?: string } | undefined;
    if (payload?.detail) {
      return payload.detail;
    }
  }
  if (error instanceof Error) {
    return error.message;
  }
  return "Error desconocido al comunicarse con el servidor.";
}

async function fetchIdentity(): Promise<AuthUser> {
  const { data } = await apiClient.get<AuthUser>("/auth/me");
  return data;
}

async function refreshAccessToken(): Promise<string | null> {
  try {
    const { data } = await apiClient.post<{ access: string }>("/auth/refresh");
    setAccessToken(data.access);
    return data.access;
  } catch {
    clearAccessToken();
    return null;
  }
}

async function hasValidSession(): Promise<boolean> {
  if (!getAccessToken()) {
    const refreshed = await refreshAccessToken();
    if (refreshed === null) {
      return false;
    }
  }

  try {
    await fetchIdentity();
    return true;
  } catch {
    const refreshed = await refreshAccessToken();
    if (refreshed === null) {
      return false;
    }
    try {
      await fetchIdentity();
      return true;
    } catch {
      clearAccessToken();
      return false;
    }
  }
}

export const authProvider: AuthProvider = {
  login: async ({ email, password }: LoginVariables) => {
    try {
      const { data } = await apiClient.post<{ access: string; user: AuthUser }>("/auth/login", {
        email,
        password,
      });
      setAccessToken(data.access);
      return { success: true, redirectTo: "/prensa/medios" };
    } catch (error) {
      return { success: false, error: new Error(describeError(error)) };
    }
  },

  logout: async () => {
    try {
      await apiClient.post("/auth/logout");
    } catch {
      // El servidor puede no tener cookie que revocar; igual limpiamos sesión local.
    } finally {
      clearAccessToken();
    }
    return { success: true, redirectTo: "/login" };
  },

  check: async () => {
    const authenticated = await hasValidSession();
    if (authenticated) {
      return { authenticated: true };
    }
    return { authenticated: false, redirectTo: "/login" };
  },

  getIdentity: async () => {
    const authenticated = await hasValidSession();
    if (!authenticated) {
      throw new Error("No hay sesión activa.");
    }
    return fetchIdentity();
  },

  register: async ({ token, password }: RegisterVariables) => {
    try {
      await apiClient.post("/auth/register", { token, password });
      return {
        success: true,
        redirectTo: "/login",
        successNotification: {
          message: "Cuenta creada",
          description: "Ya puedes iniciar sesión con tu contraseña.",
        },
      };
    } catch (error) {
      return { success: false, error: new Error(describeError(error)) };
    }
  },

  onError: async (error: unknown) => {
    if (isAxiosError(error) && error.response?.status === 401) {
      clearAccessToken();
      return { logout: true, redirectTo: "/login" };
    }
    return { error: error instanceof Error ? error : new Error(describeError(error)) };
  },
};
