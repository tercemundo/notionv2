// Auth store: holds the current user + token and exposes `login`, `register`,
// `logout` actions backed by `/api/auth/*` and `/api/me`.
//
// The token is persisted in `localStorage` (key `notion_token`) so the axios
// interceptor in `apiClient` picks it up on reload; the user object is also
// persisted (key `notion_user`) to avoid an extra `/api/me` round-trip on boot
// (it is re-verified lazily when a protected call returns 401).

import { create } from "zustand";
import type { UserRead } from "@notion/shared";
import * as authApi from "@/lib/api/auth";

const TOKEN_KEY = "notion_token";
const USER_KEY = "notion_user";

type AuthState = {
  user: UserRead | null;
  token: string | null;
  status: "idle" | "loading" | "authenticated" | "error";
  error: string | null;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string) => Promise<void>;
  logout: () => void;
  /** Rehydrate `user`/`token` from storage; idempotent. */
  hydrate: () => void;
};

function readUser(): UserRead | null {
  const raw = localStorage.getItem(USER_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as UserRead;
  } catch {
    return null;
  }
}

function persistToken(token: string, user: UserRead) {
  localStorage.setItem(TOKEN_KEY, token);
  localStorage.setItem(USER_KEY, JSON.stringify(user));
}

function clearStorage() {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
}

export const useAuth = create<AuthState>((set) => ({
  user: null,
  token: null,
  status: "idle",
  error: null,

  hydrate: () => {
    const token = localStorage.getItem(TOKEN_KEY);
    const user = readUser();
    if (token && user) {
      set({ user, token, status: "authenticated", error: null });
    } else {
      clearStorage();
      set({ user: null, token: null, status: "idle", error: null });
    }
  },

  login: async (email, password) => {
    set({ status: "loading", error: null });
    try {
      const res = await authApi.login({ email, password });
      persistToken(res.access_token, res.user);
      set({ user: res.user, token: res.access_token, status: "authenticated", error: null });
    } catch (err) {
      const detail = err instanceof Error ? err.message : "Login failed";
      const msg =
        "detail" in (err as { detail?: unknown })
          ? String((err as { detail: string }).detail)
          : detail;
      set({ status: "error", error: msg });
      throw err;
    }
  },

  register: async (email, password) => {
    set({ status: "loading", error: null });
    try {
      const res = await authApi.register({ email, password });
      persistToken(res.access_token, res.user);
      set({ user: res.user, token: res.access_token, status: "authenticated", error: null });
    } catch (err) {
      const detail = err instanceof Error ? err.message : "Registration failed";
      const msg =
        "detail" in (err as { detail?: unknown })
          ? String((err as { detail: string }).detail)
          : detail;
      set({ status: "error", error: msg });
      throw err;
    }
  },

  logout: () => {
    clearStorage();
    set({ user: null, token: null, status: "idle", error: null });
  },
}));
