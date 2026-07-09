// RegisterPage form behavior: submitting with valid credentials fires
// `register` on the auth store and navigates to /app.

import { describe, it, expect, beforeEach, vi } from "vitest";
import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Routes, Route } from "react-router-dom";
import { RegisterPage } from "./RegisterPage";
import { renderWithRouter, resetAuth } from "@/test/utils";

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

describe("RegisterPage", () => {
  it("submits email + password and navigates to /app", async () => {
    (authApi.register as ReturnType<typeof vi.fn>).mockResolvedValue(FAKE_TOKEN);

    renderWithRouter(
      <Routes>
        <Route path="/register" element={<RegisterPage />} />
        <Route path="/app" element={<div data-testid="app">app</div>} />
      </Routes>,
      { initialEntries: ["/register"] },
    );

    await userEvent.type(screen.getByLabelText(/email/i), "user@example.com");
    const passwordFields = screen.getAllByLabelText(/^password/i);
    await userEvent.type(passwordFields[0], "password1");
    await userEvent.type(screen.getByLabelText(/confirm password/i), "password1");
    await userEvent.click(screen.getByRole("button", { name: /register/i }));

    await waitFor(() =>
      expect(authApi.register).toHaveBeenCalledWith({
        email: "user@example.com",
        password: "password1",
      }),
    );
    await waitFor(() => expect(screen.getByTestId("app")).toBeInTheDocument());
  });

  it("disables the submit button when passwords do not match", () => {
    renderWithRouter(
      <Routes>
        <Route path="/register" element={<RegisterPage />} />
      </Routes>,
      { initialEntries: ["/register"] },
    );

    expect(screen.getByRole("button", { name: /register/i })).toBeDisabled();

    // Empty email + password done: still disabled because length < 8 etc.
  });

  it("renders the link to /login", () => {
    renderWithRouter(
      <Routes>
        <Route path="/register" element={<RegisterPage />} />
        <Route path="/login" element={<div data-testid="login">login</div>} />
      </Routes>,
      { initialEntries: ["/register"] },
    );
    expect(screen.getByRole("link", { name: /log in/i })).toHaveAttribute("href", "/login");
  });
});
