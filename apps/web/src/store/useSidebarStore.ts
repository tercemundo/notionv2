// UI state for the sidebar: the active workspace id and the set of expanded
// page nodes. Persisted in localStorage so the sidebar re-opens to the same
// state across reloads. The page tree itself lives in React Query.

import { create } from "zustand";
import type { UUID } from "@notion/shared";

const ACTIVE_WS_KEY = "notion.activeWorkspace";
const EXPANDED_KEY = "notion.expandedPages";

type SidebarState = {
  activeWorkspaceId: UUID | null;
  expanded: Set<UUID>;

  setActiveWorkspace: (id: UUID | null) => void;
  isExpanded: (id: UUID) => boolean;
  toggleExpand: (id: UUID) => void;
  setExpanded: (id: UUID, open: boolean) => void;
  /** Force the active workspace too (used when first load sets it from list). */
  hydrate: () => void;
};

function readExpanded(): Set<UUID> {
  try {
    const raw = localStorage.getItem(EXPANDED_KEY);
    if (!raw) return new Set();
    const arr = JSON.parse(raw) as UUID[];
    return new Set(arr);
  } catch {
    return new Set();
  }
}

function persistExpanded(s: Set<UUID>) {
  localStorage.setItem(EXPANDED_KEY, JSON.stringify([...s]));
}

export const useSidebarStore = create<SidebarState>((set, get) => ({
  activeWorkspaceId: localStorage.getItem(ACTIVE_WS_KEY),
  expanded: readExpanded(),

  setActiveWorkspace: (id) => {
    if (id) localStorage.setItem(ACTIVE_WS_KEY, id);
    else localStorage.removeItem(ACTIVE_WS_KEY);
    set({ activeWorkspaceId: id });
  },

  isExpanded: (id) => get().expanded.has(id),

  toggleExpand: (id) => {
    const next = new Set(get().expanded);
    if (next.has(id)) next.delete(id);
    else next.add(id);
    persistExpanded(next);
    set({ expanded: next });
  },

  setExpanded: (id, open) => {
    const next = new Set(get().expanded);
    if (open) next.add(id);
    else next.delete(id);
    persistExpanded(next);
    set({ expanded: next });
  },

  hydrate: () => {
    const aw = localStorage.getItem(ACTIVE_WS_KEY);
    set({ activeWorkspaceId: aw, expanded: readExpanded() });
  },
}));
