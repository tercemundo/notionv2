// Route guards for the auth flow.
//
// - `PrivateRoute`: redirects to `/login` when unauthenticated.
// - `PublicOnlyRoute`: redirects to `/app` when already authenticated. Used for
//   `/login` and `/register` so a logged-in user is bounced back to the app.

import type { ReactNode } from "react";
import { Navigate, useLocation } from "react-router-dom";
import { useAuth } from "@/store/useAuth";

type Props = { children: ReactNode };

export function PrivateRoute({ children }: Props) {
  const token = useAuth((s) => s.token);
  const location = useLocation();
  if (!token) {
    const next = encodeURIComponent(location.pathname + location.search);
    return <Navigate to={`/login?next=${next}`} replace />;
  }
  return <>{children}</>;
}

export function PublicOnlyRoute({ children }: Props) {
  const token = useAuth((s) => s.token);
  if (token) {
    return <Navigate to="/app" replace />;
  }
  return <>{children}</>;
}
