// React Query hooks for the pages domain: tree, create, update, move, delete.
//
// The tree is keyed per workspace (`["pages", "tree", workspaceId]`) so
// switching the workspace selector refetches independently. Mutations
// invalidate the active tree so the sidebar reflects changes immediately
// (realtime arrives in a later phase).

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import * as api from "@/lib/api/pages";
import type { Page, PageCreate, PageMove, PageUpdate, UUID } from "@notion/shared";

export function pageTreeKey(workspaceId: UUID) {
  return ["pages", "tree", workspaceId] as const;
}

export function pageDetailKey(pageId: UUID) {
  return ["pages", "detail", pageId] as const;
}

export function usePageTree(workspaceId: UUID | null) {
  return useQuery({
    queryKey: workspaceId ? pageTreeKey(workspaceId) : ["pages", "tree", "disabled"],
    queryFn: () => api.getPageTree(workspaceId as UUID),
    enabled: workspaceId != null,
  });
}

export function usePageDetail(pageId: UUID | null) {
  return useQuery({
    queryKey: pageId ? pageDetailKey(pageId) : ["pages", "detail", "disabled"],
    queryFn: () => api.getPage(pageId as UUID),
    enabled: pageId != null,
  });
}

export function useCreatePage(workspaceId: UUID | null) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: PageCreate) => api.createPage(workspaceId as UUID, payload),
    onSuccess: () => {
      if (workspaceId) qc.invalidateQueries({ queryKey: pageTreeKey(workspaceId) });
    },
  });
}

export function useUpdatePage(workspaceId: UUID | null) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ pageId, payload }: { pageId: UUID; payload: PageUpdate }) =>
      api.updatePage(pageId, payload),
    onSuccess: () => {
      if (workspaceId) qc.invalidateQueries({ queryKey: pageTreeKey(workspaceId) });
    },
  });
}

export function useMovePage(workspaceId: UUID | null) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ pageId, payload }: { pageId: UUID; payload: PageMove }) =>
      api.movePage(pageId, payload),
    onMutate: async ({ pageId, payload }) => {
      if (!workspaceId) return undefined;
      const key = pageTreeKey(workspaceId);
      await qc.cancelQueries({ queryKey: key });
      const prev = qc.getQueryData<import("@notion/shared").PageTreeNode[]>(key);
      if (prev) {
        const next = reparentInPlace(prev, pageId, payload.parent_id ?? null);
        qc.setQueryData(key, next);
      }
      return { prev };
    },
    onError: (_e, _vars, ctx) => {
      if (ctx?.prev && workspaceId) {
        qc.setQueryData(pageTreeKey(workspaceId), ctx.prev);
      }
    },
    onSettled: () => {
      if (workspaceId) qc.invalidateQueries({ queryKey: pageTreeKey(workspaceId) });
    },
  });
}

export function useDeletePage(workspaceId: UUID | null) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (pageId: UUID) => api.deletePage(pageId),
    onSuccess: () => {
      if (workspaceId) qc.invalidateQueries({ queryKey: pageTreeKey(workspaceId) });
    },
  });
}

/** Pure-tree reparent used for optimistic updates in `useMovePage`. */
function reparentInPlace(
  tree: import("@notion/shared").PageTreeNode[],
  pageId: UUID,
  newParentId: UUID | null,
): import("@notion/shared").PageTreeNode[] {
  const clone = JSON.parse(JSON.stringify(tree)) as import("@notion/shared").PageTreeNode[];
  const node = findAndDetach(clone, pageId);
  if (!node) return tree;
  node.parent_id = newParentId;
  if (newParentId === null) {
    return [...clone, node];
  }
  return clone.map((n) => (n.id === newParentId ? { ...n, children: [...n.children, node] } : n));
}

function findAndDetach(
  tree: import("@notion/shared").PageTreeNode[],
  pageId: UUID,
): import("@notion/shared").PageTreeNode | null {
  for (const n of tree) {
    if (n.id === pageId) {
      const idx = tree.indexOf(n);
      tree.splice(idx, 1);
      return n;
    }
    const found = findAndDetach(n.children, pageId);
    if (found) return found;
  }
  return null;
}

export type { Page };
