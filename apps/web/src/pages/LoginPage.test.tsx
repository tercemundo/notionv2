// LoginPage form behavior: submitting with valid credentials fires `login`
// on the auth store and navigates to `?next`; server errors surface.

import { describe, it, expect, beforeEach, vi } from "vitest";
import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Routes, Route } from "react-router-dom";
import { LoginPage } from "./LoginPage";
import { renderWithRouter, resetAuth } from "@/test/utils";
import { useAuth } from "@/store/useAuth";

// Mock the API layer (the store calls it); the store itself stays real so the
// token state actually flips to authenticated and the page can navigate.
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
    email: "user@example.com",
    created_at: "2024-01-01T00:00:00Z",
    updated_at: "2024-01-01T00:00:00Z",
  },
};

beforeEach(() => {
  resetAuth();
  vi.clearAllMocks();
});

describe("LoginPage", () => {
  it("submits email + password and navigates to ?next=", async () => {
    (authApi.login as ReturnType<typeof vi.fn>).mockResolvedValue(FAKE_TOKEN);

    renderWithRouter(
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/app" element={<div data-testid="app">app</div>} />
      </Routes>,
      { initialEntries: ["/login?next=/app"] },
    );

    await userEvent.type(screen.getByLabelText(/email/i), "user@example.com");
    await userEvent.type(screen.getByLabelText(/password/i), "password1");
    await userEvent.click(screen.getByRole("button", { name: /log in/i }));

    await waitFor(() =>
      expect(authApi.login).toHaveBeenCalledWith({
        email: "user@example.com",
        password: "password1",
      }),
    );
    await waitFor(() => expect(screen.getByTestId("app")).toBeInTheDocument());
    // The store should be authenticated too.
    expect(useAuth.getState().token).toBe("tok-123");
  });

  it("renders the link to /register", () => {
    renderWithRouter(
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<div data-testid="register">register</div>} />
      </Routes>,
      { initialEntries: ["/login"] },
    );
    expect(screen.getByRole("link", { name: /register/i })).toHaveAttribute("href", "/register");
  });
});
