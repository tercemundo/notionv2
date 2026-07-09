// Slash-command popover: opens the menu when the user types `/` at the start
// of an empty block (or after a space). The menu filters by the text typed
// after `/`, arrow-keys navigate, Enter/Tab select, Escape closes.

import { useEffect, useMemo, useRef, useState } from "react";
import { Box, Paper, Stack, Typography } from "@mui/material";
import type { BlockType } from "@notion/shared";
import { BLOCK_TYPE_META } from "@notion/shared";

type SlashMenuProps = {
  /** Filter text typed after the leading `/`. */
  query: string;
  /** Position of the anchor (caret) in viewport coordinates. */
  anchor: { x: number; y: number } | null;
  /** Active index for keyboard nav (driven by parent). */
  activeIdx?: number;
  onPick: (type: BlockType) => void;
  onClose: () => void;
};

/** Headless menu driven by the editor handler. Renders a filtered list. */
export function SlashMenu({ query, anchor, activeIdx = 0, onPick, onClose }: SlashMenuProps) {
  const options = useMemo(() => {
    const q = query.toLowerCase();
    return BLOCK_TYPE_META.filter((m) => {
      if (!q) return true;
      return (
        m.label.toLowerCase().includes(q) ||
        m.type.toLowerCase().includes(q) ||
        (m.shortcut ?? "").toLowerCase().includes(q)
      );
    });
  }, [query]);

  const [active, setActive] = useState(0);
  const ref = useRef<HTMLDivElement>(null);

  // Sync internal `active` when parent's `activeIdx` changes (keyboard nav).
  useEffect(() => {
    setActive(activeIdx);
  }, [activeIdx]);

  // Reset active index when filter changes.
  useEffect(() => {
    setActive(0);
  }, [query]);

  // Keep focus-driven highlight visible.
  useEffect(() => {
    const el = ref.current?.querySelector<HTMLElement>(`[data-idx="${active}"]`);
    if (el && typeof el.scrollIntoView === "function") el.scrollIntoView({ block: "nearest" });
  }, [active]);

  // Listen for arrow/escape/enter via keydown handled in editor: we expose the
  // handlers so the parent page can wire them up. This component is mostly
  // visual; the keyboard nav is handled by PageEditor via imperative calls
  // (see SlashMenuHandle).
  if (!anchor) return null;

  void onClose;

  return (
    <Paper
      ref={ref}
      elevation={6}
      sx={{
        position: "fixed",
        left: anchor.x,
        top: anchor.y,
        width: 280,
        maxHeight: 320,
        overflowY: "auto",
        zIndex: (t) => t.zIndex.modal,
        py: 0.5,
      }}
      role="listbox"
      aria-label="block types"
    >
      {options.length === 0 && (
        <Typography color="text.secondary" fontSize={13} sx={{ px: 2, py: 1 }}>
          No result
        </Typography>
      )}
      <Stack spacing={0}>
      {options.map((m, i) => (
          <Box
            key={m.type}
            data-idx={i}
            role="option"
            aria-selected={i === active}
            onClick={() => onPick(m.type)}
            onMouseEnter={() => setActive(i)}
            sx={{
              display: "flex",
              alignItems: "center",
              gap: 1.5,
              px: 1.5,
              py: 0.75,
              cursor: "pointer",
              borderRadius: 1,
              bgcolor: i === active ? "action.selected" : "transparent",
              "&:hover": { bgcolor: "action.hover" },
            }}
          >
            <Box
              sx={{
                width: 28,
                height: 28,
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                border: (t) => `1px solid ${t.palette.divider}`,
                borderRadius: 1,
                fontWeight: 600,
                fontSize: "0.85rem",
                flexShrink: 0,
              }}
            >
              {m.icon}
            </Box>
            <Box sx={{ minWidth: 0 }}>
              <Typography fontSize={14} fontWeight={500}>
                {m.label}
              </Typography>
              {m.shortcut && (
                <Typography fontSize={12} color="text.secondary">
                  {m.shortcut}
                </Typography>
              )}
            </Box>
          </Box>
        ))}
      </Stack>
    </Paper>
  );
}
