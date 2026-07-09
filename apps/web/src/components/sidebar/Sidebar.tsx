// Sidebar: workspace selector + recursive page tree with drag&drop reparenting.
//
// DnD contract: dropping a page over another page reparents the dragged page
// (becomes a child of the drop target). The pages API only models parent/
// child, so sibling reordering is intentionally unsupported here (the blocks
// domain, used by the editor in section 10, supports fractional reordering).

import { useMemo, useState } from "react";
import {
  Box,
  Button,
  CircularProgress,
  FormControl,
  MenuItem,
  Select,
  Stack,
  Typography,
} from "@mui/material";
import AddIcon from "@mui/icons-material/Add";
import {
  DndContext,
  PointerSensor,
  useSensor,
  useSensors,
  type DragEndEvent,
} from "@dnd-kit/core";
import { SortableContext, rectSortingStrategy } from "@dnd-kit/sortable";
import type { PageTreeNode, UUID } from "@notion/shared";
import { useWorkspaces, useCreateWorkspace } from "@/hooks/useWorkspaces";
import { usePageTree, useCreatePage, useMovePage, useDeletePage } from "@/hooks/usePages";
import { useSidebarStore } from "@/store/useSidebarStore";
import { PageNode } from "./PageNode";

type Props = {
  selectedPageId: UUID | null;
  onSelectPage: (id: UUID | null) => void;
};

export function Sidebar({ selectedPageId, onSelectPage }: Props) {
  const workspaces = useWorkspaces(true);
  const activeWorkspaceId = useSidebarStore((s) => s.activeWorkspaceId);
  const setActiveWorkspace = useSidebarStore((s) => s.setActiveWorkspace);
  const toggleExpand = useSidebarStore((s) => s.toggleExpand);

  const tree = usePageTree(activeWorkspaceId);
  const createPage = useCreatePage(activeWorkspaceId);
  const movePage = useMovePage(activeWorkspaceId);
  const deletePage = useDeletePage(activeWorkspaceId);
  const createWorkspace = useCreateWorkspace();

  const [overId, setOverId] = useState<UUID | null>(null);
  const sensors = useSensors(useSensor(PointerSensor, { activationConstraint: { distance: 4 } }));

  // Auto-pick first workspace once when list arrives and none is active.
  const effectiveWsId: UUID | null = useMemo(() => {
    if (activeWorkspaceId) return activeWorkspaceId;
    if (workspaces.data && workspaces.data.length > 0) {
      setActiveWorkspace(workspaces.data[0].id);
      return workspaces.data[0].id;
    }
    return null;
  }, [activeWorkspaceId, workspaces.data, setActiveWorkspace]);

  const flatIds = useMemo(() => collectIds(tree.data ?? []), [tree.data]);

  const onDragEnd = (e: DragEndEvent) => {
    setOverId(null);
    const { active, over } = e;
    if (!over || active.id === over.id) return;
    const newParentId = String(over.id);
    const pageId = String(active.id);
    movePage.mutate(
      { pageId, payload: { parent_id: newParentId } },
      {
        onSuccess: () => {
          // Keep the new parent expanded so the moved page is visible.
          if (newParentId) {
            const isExp = useSidebarStore.getState().isExpanded(newParentId);
            if (!isExp) useSidebarStore.getState().toggleExpand(newParentId);
          }
        },
      },
    );
  };

  const noWorkspaces = !workspaces.isLoading && (workspaces.data?.length ?? 0) === 0;

  return (
    <Box
      sx={{
        width: 280,
        flexShrink: 0,
        height: "100%",
        borderRight: (t) => `1px solid ${t.palette.divider}`,
        bgcolor: "background.paper",
        overflowY: "auto",
        py: 1,
      }}
    >
      <Stack spacing={1} sx={{ px: 1 }}>
        <FormControl size="small" fullWidth>
          <Select
            value={effectiveWsId ?? ""}
            onChange={(e) => setActiveWorkspace(e.target.value as UUID)}
            displayEmpty
            renderValue={(v) => {
              const ws = workspaces.data?.find((w) => w.id === v);
              return ws ? ws.name : "Select workspace";
            }}
          >
            {workspaces.isLoading && <MenuItem disabled>Loading…</MenuItem>}
            {workspaces.data?.map((ws) => (
              <MenuItem key={ws.id} value={ws.id}>
                {ws.name}
              </MenuItem>
            ))}
            {(!workspaces.data || workspaces.data.length === 0) && (
              <MenuItem disabled>No workspaces yet</MenuItem>
            )}
          </Select>
        </FormControl>

        <Button
          size="small"
          startIcon={<AddIcon />}
          variant="outlined"
          fullWidth
          onClick={() => {
            if (!effectiveWsId) return;
            createPage.mutate(
              { title: "Untitled", parent_id: null },
              { onSuccess: (page) => onSelectPage(page.id) },
            );
          }}
          disabled={!effectiveWsId}
        >
          New root page
        </Button>

        {noWorkspaces && (
          <Button
            size="small"
            startIcon={<AddIcon />}
            variant="contained"
            fullWidth
            onClick={() =>
              createWorkspace.mutate(
                { name: "My workspace" },
                {
                  onSuccess: (ws) => {
                    setActiveWorkspace(ws.id);
                    createPage.mutate(
                      { title: "Welcome", parent_id: null },
                      { onSuccess: (page) => onSelectPage(page.id) },
                    );
                  },
                },
              )
            }
          >
            Create first workspace
          </Button>
        )}
      </Stack>

      <Box sx={{ mt: 1, px: 1 }}>
        {tree.isLoading && (
          <Stack alignItems="center" sx={{ py: 2 }}>
            <CircularProgress size={20} />
          </Stack>
        )}
        {tree.isError && (
          <Typography color="error" fontSize={14} sx={{ px: 1 }}>
            Could not load pages
          </Typography>
        )}
        {!tree.isLoading && (tree.data?.length ?? 0) === 0 && (
          <Typography color="text.secondary" fontSize={14} sx={{ px: 1 }}>
            No pages yet.
          </Typography>
        )}

        <DndContext
          sensors={sensors}
          onDragStart={() => undefined}
          onDragOver={(e) => setOverId(e.over?.id ? String(e.over.id) : null)}
          onDragEnd={onDragEnd}
          onDragCancel={() => setOverId(null)}
        >
          <SortableContext items={flatIds} strategy={rectSortingStrategy}>
            {tree.data?.map((node) => (
              <PageNode
                key={node.id}
                node={node}
                depth={0}
                onToggle={toggleExpand}
                onAddChild={(parentId) =>
                  createPage.mutate(
                    { title: "Untitled", parent_id: parentId },
                    {
                      onSuccess: (page) => {
                        onSelectPage(page.id);
                        if (!useSidebarStore.getState().isExpanded(parentId)) toggleExpand(parentId);
                      },
                    },
                  )
                }
                onSelect={onSelectPage}
                onDelete={(id) =>
                  deletePage.mutate(id, {
                    onSuccess: () => {
                      if (selectedPageId === id) onSelectPage(null);
                    },
                  })
                }
                selectedId={selectedPageId}
                overId={overId}
              />
            ))}
          </SortableContext>
        </DndContext>
      </Box>
    </Box>
  );
}

/** Flatten a tree into the list of node ids (used as `SortableContext.items`). */
function collectIds(nodes: PageTreeNode[]): UUID[] {
  const out: UUID[] = [];
  for (const n of nodes) {
    out.push(n.id);
    out.push(...collectIds(n.children));
  }
  return out;
}