// React Query hooks for the workspaces domain: list + create.
//
// `useWorkspaces` is enabled only when authenticated (the backend returns 401
// otherwise, which the apiClient interceptor already turns into a token clear).

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import * as api from "@/lib/api/workspaces";
import type { WorkspaceCreate } from "@notion/shared";

export const WORKSPACES_KEY = ["workspaces"];

export function useWorkspaces(enabled = true) {
  return useQuery({
    queryKey: WORKSPACES_KEY,
    queryFn: () => api.listWorkspaces(),
    enabled,
  });
}

export function useCreateWorkspace() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: WorkspaceCreate) => api.createWorkspace(payload),
    onSuccess: () => qc.invalidateQueries({ queryKey: WORKSPACES_KEY }),
  });
}
