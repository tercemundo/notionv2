// React Query hooks for the blocks domain: list, create, update, delete, move.
//
// The list is keyed per page (["blocks", pageId]) so each page caches
// independently. Mutations invalidate the page's block list so the editor
// refetches the canonical server state after each change.
//
// `updateBlock` is debounced by the editor (500ms per block); the hook itself
// does optimistic update on `onMutate` so the editor keeps feeling snappy.

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import * as api from "@/lib/api/blocks";
import type { BlockRead, BlockCreatePayload, BlockUpdatePayload, BlockMovePayload, UUID } from "@notion/shared";

export function blocksKey(pageId: UUID) {
  return ["blocks", pageId] as const;
}

export function useBlocks(pageId: UUID | null) {
  return useQuery({
    queryKey: pageId ? blocksKey(pageId) : ["blocks", "disabled"],
    queryFn: () => api.listBlocks(pageId as UUID),
    enabled: pageId != null,
  });
}

export function useCreateBlock(pageId: UUID | null) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: BlockCreatePayload) => api.createBlock(pageId as UUID, payload),
    onSuccess: (block) => {
      if (!pageId) return;
      // Optimistic-friendly: drop the block into the cache so the editor
      // immediately sees it (it'll find it by temp/local id then reconcile).
      const key = blocksKey(pageId);
      const prev = qc.getQueryData<BlockRead[]>(key);
      if (prev) {
        qc.setQueryData(key, [...prev, block]);
      }
      qc.invalidateQueries({ queryKey: key });
    },
  });
}

export function useUpdateBlock(pageId: UUID | null) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ blockId, payload }: { blockId: UUID; payload: BlockUpdatePayload }) =>
      api.updateBlock(blockId, payload),
    onMutate: async ({ blockId, payload }) => {
      if (!pageId) return undefined;
      const key = blocksKey(pageId);
      await qc.cancelQueries({ queryKey: key });
      const prev = qc.getQueryData<BlockRead[]>(key);
      if (prev) {
        const next = prev.map((b) =>
          b.id === blockId
            ? {
                ...b,
                ...(payload.type ? { type: payload.type } : {}),
                ...(payload.content ? { content: payload.content } : {}),
              }
            : b,
        );
        qc.setQueryData(key, next);
      }
      return { prev };
    },
    onError: (_e, _vars, ctx) => {
      if (ctx?.prev && pageId) qc.setQueryData(blocksKey(pageId), ctx.prev);
    },
    onSettled: () => {
      if (pageId) qc.invalidateQueries({ queryKey: blocksKey(pageId) });
    },
  });
}

export function useDeleteBlock(pageId: UUID | null) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (blockId: UUID) => api.deleteBlock(blockId),
    onMutate: async (blockId) => {
      if (!pageId) return undefined;
      const key = blocksKey(pageId);
      await qc.cancelQueries({ queryKey: key });
      const prev = qc.getQueryData<BlockRead[]>(key);
      if (prev) {
        // Remove the block AND any descendant blocks nesting under it.
        // For the MVP we only persist root blocks (parent_block_id null),
        // so a simple filter by id suffices; the cascade delete is handled
        // by the FK on the backend.
        qc.setQueryData(
          key,
          prev.filter((b) => b.id !== blockId),
        );
      }
      return { prev };
    },
    onError: (_e, _vars, ctx) => {
      if (ctx?.prev && pageId) qc.setQueryData(blocksKey(pageId), ctx.prev);
    },
    onSettled: () => {
      if (pageId) qc.invalidateQueries({ queryKey: blocksKey(pageId) });
    },
  });
}

export function useMoveBlock(pageId: UUID | null) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ blockId, payload }: { blockId: UUID; payload: BlockMovePayload }) =>
      api.moveBlock(blockId, payload),
    onSettled: () => {
      if (pageId) qc.invalidateQueries({ queryKey: blocksKey(pageId) });
    },
  });
}
