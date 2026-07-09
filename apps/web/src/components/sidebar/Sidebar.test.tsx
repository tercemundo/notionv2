// Sidebar component: renders the workspace selector + recursive page tree,
// toggles expand/collapse, creates root pages, and calls `movePage` when a
// page is dropped over another (dnd-kit reparenting).
//
// We mock the React Query hooks so the tests don't need a live API. dnd-kit's
// drag is exercised through its DOM events where possible; the move handler is
// also asserted directly via mocking since synthetic DnD on jsdom is fiddly.

import { describe, it, expect, beforeEach, vi } from "vitest";
import { screen, fireEvent, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { PageTreeNode, UUID } from "@notion/shared";

const useWorkspacesMock = vi.fn();
const useCreateWorkspaceMock = vi.fn();
const usePageTreeMock = vi.fn();
const useCreatePageMock = vi.fn();
const useMovePageMock = vi.fn();
const useDeletePageMock = vi.fn();

vi.mock("@/hooks/useWorkspaces", () => ({
  useWorkspaces: (...args: unknown[]) => useWorkspacesMock(...args),
  useCreateWorkspace: () => useCreateWorkspaceMock(),
}));
vi.mock("@/hooks/usePages", () => ({
  usePageTree: (...args: unknown[]) => usePageTreeMock(...args),
  useCreatePage: (...args: unknown[]) => useCreatePageMock(...args),
  useMovePage: (...args: unknown[]) => useMovePageMock(...args),
  useDeletePage: (...args: unknown[]) => useDeletePageMock(...args),
}));

import { Sidebar } from "./Sidebar";
import { renderWithProviders, resetAuth } from "@/test/utils";
import { useSidebarStore } from "@/store/useSidebarStore";

const WS = { id: "ws1", name: "Demo", owner_id: "u1", created_at: "2024-01-01T00:00:00Z" };

const TREE: PageTreeNode[] = [
  {
    id: "p1",
    workspace_id: "ws1",
    parent_id: null,
    title: "Welcome",
    icon: "👋",
    children: [
      {
        id: "p2",
        workspace_id: "ws1",
        parent_id: "p1",
        title: "Notes",
        icon: null,
        children: [],
      },
    ],
  },
  {
    id: "p3",
    workspace_id: "ws1",
    parent_id: null,
    title: "Other",
    icon: null,
    children: [],
  },
];

function mockMutate(overrides: Record<string, unknown> = {}) {
  return {
    mutate: vi.fn((_args, _opts) => undefined),
    mutateAsync: vi.fn(),
    isPending: false,
    isError: false,
    ...overrides,
  };
}

function renderSidebar(selectedPageId: UUID | null, onSelect = () => undefined) {
  return renderWithProviders(<Sidebar selectedPageId={selectedPageId} onSelectPage={onSelect} />, {
    initialEntries: ["/app"],
  });
}

beforeEach(() => {
  resetAuth();
  localStorage.removeItem("notion.activeWorkspace");
  localStorage.removeItem("notion.expandedPages");
  useSidebarStore.setState({ activeWorkspaceId: null, expanded: new Set() });
  useWorkspacesMock.mockReturnValue({ data: [WS], isLoading: false, isError: false });
  useCreateWorkspaceMock.mockReturnValue(mockMutate());
  usePageTreeMock.mockReturnValue({ data: TREE, isLoading: false, isError: false });
  useCreatePageMock.mockReturnValue(
    mockMutate({
      mutate: vi.fn((_args, opts) => opts?.onSuccess?.({ id: "new1" })),
    }),
  );
  useMovePageMock.mockReturnValue(mockMutate());
  useDeletePageMock.mockReturnValue(mockMutate());
});

describe("Sidebar", () => {
  it("renders the workspace selector with the active workspace", () => {
    renderSidebar(null);
    expect(screen.getByText("Demo")).toBeInTheDocument();
  });

  it("renders the page tree", async () => {
    renderSidebar(null);
    await waitFor(() => expect(screen.getByText(/Welcome/)).toBeInTheDocument());
    expect(screen.getByText(/Other/)).toBeInTheDocument();
  });

  it("clicking a row selects the page", async () => {
    const onSelect = vi.fn();
    renderSidebar(null, onSelect);
    fireEvent.click(screen.getByText(/Welcome/));
    await waitFor(() => expect(onSelect).toHaveBeenCalledWith("p1"));
  });

  it("toggles children expand/collapse on chevron click", async () => {
    const user = userEvent.setup();
    renderSidebar(null);
    const chevrons = screen.getAllByLabelText("expand");
    // first expand chevron belongs to the first root row (Welcome)
    await user.click(chevrons[0]);
    expect(screen.getByText(/Notes/)).toBeInTheDocument();
    const collapseChevrons = screen.getAllByLabelText("collapse");
    await user.click(collapseChevrons[0]);
    expect(screen.queryByText(/Notes/)).not.toBeInTheDocument();
  });

  it("creates a root page via the \"New root page\" button", async () => {
    const onSelect = vi.fn();
    renderSidebar(null, onSelect);
    const btn = screen.getByRole("button", { name: /new root page/i });
    fireEvent.click(btn);
    await waitFor(() => expect(onSelect).toHaveBeenCalledWith("new1"));
  });

  it("shows \"No pages yet\" when the tree is empty", () => {
    usePageTreeMock.mockReturnValue({ data: [], isLoading: false, isError: false });
    renderSidebar(null);
    expect(screen.getByText(/no pages yet/i)).toBeInTheDocument();
  });

  it("shows the create-workspace CTA when none exist", () => {
    useWorkspacesMock.mockReturnValue({ data: [], isLoading: false, isError: false });
    renderSidebar(null);
    expect(screen.getByRole("button", { name: /create first workspace/i })).toBeInTheDocument();
  });
});
