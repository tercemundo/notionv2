// Per-block sortable wrapper that lets the editor reorder blocks via dnd-kit.
//
// This component is rendered by the editor's `renderElement` as the root of
// each block. It:
//   - registers the block as a sortable item (`useSortable({ id: blockId })`)
//   - applies the drag transform + transition to the row
//   - renders a hover handle (⋮⋮) on the left wired to the dnd listeners
//   - forwards Slate's `attributes` + children to the inner `BlockElementRenderer`
//
// The handle is `contentEditable={false}` so typing/caret never enters it.

import { Box } from "@mui/material";
import DragIndicatorIcon from "@mui/icons-material/DragIndicator";
import { useSortable } from "@dnd-kit/sortable";
import { CSS } from "@dnd-kit/utilities";
import type { BlockElement } from "@/lib/slate";
import { BlockElementRenderer } from "./Element";

type Props = {
  element: BlockElement;
  attributes: Record<string, unknown>;
  children: React.ReactNode;
};

export function BlockSortable({ element, attributes, children }: Props) {
  const sortable = useSortable({
    id: element.blockId,
    data: { type: "block", blockId: element.blockId, element },
  });
  const { setNodeRef, setActivatorNodeRef, attributes: listeners, transform, transition, isDragging } = sortable;

  const style: React.CSSProperties = {
    transform: CSS.Translate.toString(transform),
    transition,
    opacity: isDragging ? 0.4 : 1,
    display: "flex",
    alignItems: "flex-start",
  };

  return (
    <Box ref={setNodeRef} style={style} {...attributes} sx={{ "&:hover .drag-handle": { opacity: 1 } }}>
      <Box
        ref={setActivatorNodeRef}
        className="drag-handle"
        contentEditable={false}
        sx={{
          flexShrink: 0,
          width: 18,
          opacity: 0,
          transition: "opacity 120ms",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          cursor: "grab",
          mt: "0.25em",
          userSelect: "none",
        }}
        {...listeners}
      >
        <DragIndicatorIcon fontSize="small" sx={{ color: "text.secondary" }} />
      </Box>
      <Box sx={{ flex: 1, minWidth: 0 }}>
        <BlockElementRenderer element={element} attributes={attributes}>
          {children}
        </BlockElementRenderer>
      </Box>
    </Box>
  );
}

// DragIndicator is our only icon; we use MUI's default styling via `sx`.
