// Recursive `PageNode` row in the sidebar tree.
//
// Each row is a dnd-kit sortable item; dropping another row over this one
// reparents the dragged page to be a child of this one (the backend `pages`
// API only supports reparenting via `POST /api/pages/{id}/move`, see section
// 5 of the todo`). Reordering among siblings is supported by the blocks
// domain, not by the pages domain (which only models parent/child), so this
// MVP limit is intentional and matches the backend contract.

import {
  Box,
  IconButton,
  Stack,
  Typography,
  useTheme,
  type Theme,
} from "@mui/material";
import {
  ChevronRight as ChevronRightIcon,
  ExpandMore as ExpandMoreIcon,
  Add as AddIcon,
  DeleteOutline as DeleteIcon,
} from "@mui/icons-material";
import { useSortable } from "@dnd-kit/sortable";
import { CSS } from "@dnd-kit/utilities";
import type { PageTreeNode, UUID } from "@notion/shared";
import { useSidebarStore } from "@/store/useSidebarStore";

type Props = {
  node: PageTreeNode;
  depth: number;
  onToggle: (id: UUID) => void;
  onAddChild: (parentId: UUID) => void;
  onSelect: (id: UUID) => void;
  onDelete: (id: UUID) => void;
  selectedId: UUID | null;
  /** Active dnd-kit drop target id across the whole tree (null when not over). */
  overId: UUID | null;
};

export function PageNode({
  node,
  depth,
  onToggle,
  onAddChild,
  onSelect,
  onDelete,
  selectedId,
  overId,
}: Props) {
  const theme = useTheme<Theme>();
  const isOpen = useSidebarStore((s) => s.expanded.has(node.id));
  const sortable = useSortable({ id: node.id, data: { type: "page", node } });
  const { attributes, listeners, setNodeRef, transform, transition, isDragging } = sortable;

  const style = {
    transform: CSS.Translate.toString(transform),
    transition,
    opacity: isDragging ? 0.4 : 1,
  } as const;

  const hasChildren = node.children.length > 0;
  const selected = selectedId === node.id;
  const isDndOver = overId === node.id;

  return (
    <Box>
      <Stack
        ref={setNodeRef}
        direction="row"
        alignItems="center"
        spacing={0.5}
        sx={{
          pl: 0.5 + depth * 1.5,
          py: 0.25,
          pr: 0.5,
          borderRadius: 1,
          cursor: "pointer",
          userSelect: "none",
          bgcolor: selected
            ? theme.palette.action.selected
            : isDndOver
              ? theme.palette.action.hover
              : "transparent",
          border: isDndOver ? `1px dashed ${theme.palette.primary.main}` : "none",
          "&:hover > .row-actions": { visibility: "visible" },
          ...style,
        }}
        onClick={() => onSelect(node.id)}
      >
        <IconButton
          size="small"
          onClick={(e) => {
            e.stopPropagation();
            onToggle(node.id);
          }}
          aria-label={isOpen ? "collapse" : "expand"}
          sx={{ visibility: hasChildren ? "visible" : "hidden" }}
        >
          {isOpen ? <ExpandMoreIcon fontSize="small" /> : <ChevronRightIcon fontSize="small" />}
        </IconButton>

        <Typography
          noWrap
          {...attributes}
          {...listeners}
          sx={{ flex: 1, fontSize: 14, py: 0.25 }}
        >
          {node.icon ? `${node.icon} ` : ""}
          {node.title}
        </Typography>

        <Box className="row-actions" sx={{ visibility: "hidden", display: "flex" }}>
          <IconButton
            size="small"
            aria-label="add child page"
            onClick={(e) => {
              e.stopPropagation();
              onAddChild(node.id);
            }}
          >
            <AddIcon fontSize="small" />
          </IconButton>
          <IconButton
            size="small"
            aria-label="delete page"
            onClick={(e) => {
              e.stopPropagation();
              onDelete(node.id);
            }}
          >
            <DeleteIcon fontSize="small" />
          </IconButton>
        </Box>
      </Stack>

      {isOpen && hasChildren && (
        <Box>
          {node.children.map((child) => (
            <PageNode
              key={child.id}
              node={child}
              depth={depth + 1}
              onToggle={onToggle}
              onAddChild={onAddChild}
              onSelect={onSelect}
              onDelete={onDelete}
              selectedId={selectedId}
              overId={overId}
            />
          ))}
          <Stack
            direction="row"
            alignItems="center"
            spacing={0.5}
            sx={{ pl: 0.5 + (depth + 1) * 1.5, py: 0.25, opacity: 0.6, cursor: "pointer" }}
            onClick={(e) => {
              e.stopPropagation();
              onAddChild(node.id);
            }}
          >
            <AddIcon fontSize="small" />
            <Typography fontSize={14}>New page</Typography>
          </Stack>
        </Box>
      )}
    </Box>
  );
}
