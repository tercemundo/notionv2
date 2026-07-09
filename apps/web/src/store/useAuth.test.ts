// Auth store behavior: login / register persist token + user, logout clears.

import { describe, it, expect, beforeEach, vi } from "vitest";
import { useAuth } from "./useAuth";
import { resetAuth } from "@/test/utils";

// Mock the API layer so the store never hits the network.
vi.mock("@/lib/api/auth", () => ({
  login: vi.fn(),
  register: vi.fn(),
  getMe: vi.fn(),
}));

import * as authApi from "@/lib/api/auth";

const FAKE_TOKEN = {
  access_token: "tok-123",
  token_type: "bearer" as const,
  user: {
    id: "u1",
    email: "u@example.com",
    created_at: "2024-01-01T00:00:00Z",
    updated_at: "2024-01-01T00:00:00Z",
  },
};

beforeEach(() => {
  resetAuth();
  vi.clearAllMocks();
});

describe("useAuth", () => {
  it("login persists token and user", async () => {
    (authApi.login as ReturnType<typeof vi.fn>).mockResolvedValue(FAKE_TOKEN);
    await useAuth.getState().login("u@example.com", "password");
    const s = useAuth.getState();
    expect(s.token).toBe("tok-123");
    expect(s.user?.email).toBe("u@example.com");
    expect(s.status).toBe("authenticated");
    expect(localStorage.getItem("notion_token")).toBe("tok-123");
    expect(JSON.parse(localStorage.getItem("notion_user") ?? "null").email).toBe("u@example.com");
  });

  it("register persists token and user", async () => {
    (authApi.register as ReturnType<typeof vi.fn>).mockResolvedValue(FAKE_TOKEN);
    await useAuth.getState().register("u@example.com", "password");
    const s = useAuth.getState();
    expect(s.status).toBe("authenticated");
    expect(s.token).toBe("tok-123");
    expect(s.user?.email).toBe("u@example.com");
  });

  it("failure on login sets error state and rethrows", async () => {
    (authApi.login as ReturnType<typeof vi.fn>).mockRejectedValue({ detail: "bad" });
    await expect(useAuth.getState().login("u@example.com", "x")).rejects.toBeTruthy();
    const s = useAuth.getState();
    expect(s.status).toBe("error");
    expect(s.user).toBeNull();
    expect(s.token).toBeNull();
  });

  it("logout clears persisted state", async () => {
    localStorage.setItem("notion_token", "x");
    localStorage.setItem("notion_user", "{}");
    useAuth.setState({ user: FAKE_TOKEN.user, token: "x", status: "authenticated", error: null });
    useAuth.getState().logout();
    const s = useAuth.getState();
    expect(s.user).toBeNull();
    expect(s.token).toBeNull();
    expect(s.status).toBe("idle");
    expect(localStorage.getItem("notion_token")).toBeNull();
    expect(localStorage.getItem("notion_user")).toBeNull();
  });

  it("hydrate restores user from storage", () => {
    localStorage.setItem("notion_token", "tok");
    localStorage.setItem("notion_user", JSON.stringify(FAKE_TOKEN.user));
    useAuth.getState().hydrate();
    const s = useAuth.getState();
    expect(s.status).toBe("authenticated");
    expect(s.token).toBe("tok");
    expect(s.user?.email).toBe("u@example.com");
  });

  it("hydrate clears stale/incomplete state", () => {
    localStorage.setItem("notion_token", "tok");
    // no user
    useAuth.getState().hydrate();
    const s = useAuth.getState();
    expect(s.status).toBe("idle");
    expect(s.token).toBeNull();
    expect(localStorage.getItem("notion_token")).toBeNull();
  });
});
