// Helpers for rendering components that depend on react-router + the auth store.
//
// `renderWithRouter` wraps the element in a `MemoryRouter` so tests can drive
// navigation deterministically. Tests can override the initial auth state via
// `auth` to simulate logged-in / logged-out scenarios.

import type { ReactElement } from "react";
import { render } from "@testing-library/react";
import { MemoryRouter, Routes, Route } from "react-router-dom";
import { useAuth } from "@/store/useAuth";

type Options = {
  initialEntries?: string[];
};

export function renderWithRouter(ui: ReactElement, opts: Options = {}) {
  return render(<MemoryRouter initialEntries={opts.initialEntries ?? ["/"]}>{ui}</MemoryRouter>);
}

/** Reset the auth store to a clean state (no token, no user) before each test. */
export function resetAuth() {
  localStorage.clear();
  useAuth.setState({
    user: null,
    token: null,
    status: "idle",
    error: null,
  });
}

/** Force the auth store into the authenticated state with the given token/user. */
export function setAuthenticated(token = "fake-token", email = "user@example.com") {
  localStorage.setItem("notion_token", token);
  useAuth.setState({
    user: {
      id: "user-id",
      email,
      created_at: "2024-01-01T00:00:00Z",
      updated_at: "2024-01-01T00:00:00Z",
    },
    token,
    status: "authenticated",
    error: null,
  });
}

/**
 * Render a single element as a route under a MemoryRouter with a fallback route.
 * Useful when the element under test uses <Link/> or <Navigate/> and you want
 * to assert where the user ends up.
 */
export function renderRoute(path: string, element: ReactElement, opts: Options = {}) {
  return render(
    <MemoryRouter initialEntries={opts.initialEntries ?? [path]}>
      <Routes>
        <Route path={path} element={element} />
        <Route path="*" element={<div data-testid="fallback">fallback</div>} />
      </Routes>
    </MemoryRouter>,
  );
}

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";

/** Fresh QueryClient with cache disabled (retries=0, gcTime=0). */
export function makeQueryClient() {
  return new QueryClient({
    defaultOptions: {
      queries: { retry: false, gcTime: 0, staleTime: 0, refetchOnWindowFocus: false },
      mutations: { retry: false },
    },
  });
}

/** Render with router + a fresh QueryClientProvider. */
export function renderWithProviders(
  ui: ReactElement,
  opts: { initialEntries?: string[]; queryClient?: QueryClient } = {},
) {
  const client = opts.queryClient ?? makeQueryClient();
  return {
    client,
    ...render(
      <QueryClientProvider client={client}>
        <MemoryRouter initialEntries={opts.initialEntries ?? ["/"]}>{ui}</MemoryRouter>
      </QueryClientProvider>,
    ),
  };
}
