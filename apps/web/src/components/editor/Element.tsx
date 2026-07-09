// Custom `Element` rendering for Slate: one component per Notion block type.
//
// Each block renders the appropriate MUI typography variant / wrapper so the
// editor visually matches Notion. For checkboxes/toggles/code/dividers we
// render the controls inline; the text itself is still Slate-edited normally.
//
// Numbered lists use CSS counters (set on `PageEditor`'s root) so the marker
// recomputes correctly as blocks are reordered.

import type { ReactNode } from "react";
import { Box, Checkbox, Paper, Typography, useTheme, type Theme } from "@mui/material";
import { Element } from "slate";
import type { BlockType, TodoContent } from "@notion/shared";
import type { BlockElement } from "@/lib/slate";

type RenderElementProps = {
  element: Element;
  children: ReactNode;
  attributes: Record<string, unknown>;
};

/** Dispatch by `element.type` to a per-type renderer. */
export function BlockElementRenderer({
  element,
  children,
  attributes,
}: RenderElementProps & {
  element: BlockElement;
}) {
  const type = element.type as BlockType;
  switch (type) {
    case "heading1":
      return <Heading variant="h4" comp="h1" attrs={attributes}>{children}</Heading>;
    case "heading2":
      return <Heading variant="h5" comp="h2" attrs={attributes}>{children}</Heading>;
    case "heading3":
      return <Heading variant="h6" comp="h3" attrs={attributes}>{children}</Heading>;
    case "bullet_list":
      return <Bullet attrs={attributes}>{children}</Bullet>;
    case "numbered_list":
      return <Numbered attrs={attributes}>{children}</Numbered>;
    case "todo":
      return <Todo attrs={attributes} element={element}>{children}</Todo>;
    case "toggle":
      return <Toggle attrs={attributes}>{children}</Toggle>;
    case "quote":
      return <Quote attrs={attributes}>{children}</Quote>;
    case "code":
      return <Code attrs={attributes}>{children}</Code>;
    case "divider":
      return <Divider attrs={attributes} />;
    case "paragraph":
    default:
      return <Paragraph attrs={attributes}>{children}</Paragraph>;
  }
}

function Paragraph({ attrs, children }: { attrs: Record<string, unknown>; children: ReactNode }) {
  return (
    <Typography component="p" variant="body1" {...attrs} sx={lineStyle}>
      {children}
    </Typography>
  );
}

function Heading({
  attrs,
  children,
  variant,
  comp,
}: {
  attrs: Record<string, unknown>;
  children: ReactNode;
  variant: "h4" | "h5" | "h6";
  comp: "h1" | "h2" | "h3";
}) {
  return (
    <Typography component={comp} variant={variant} {...attrs} sx={{ mt: 1.5, mb: 0.5, fontWeight: 600 }}>
      {children}
    </Typography>
  );
}

function Bullet({ attrs, children }: { attrs: Record<string, unknown>; children: ReactNode }) {
  return (
    <Box component="div" {...attrs} sx={{ display: "flex", alignItems: "flex-start", gap: 1, py: 0.25 }}>
      <Box component="span" sx={{ fontSize: "1rem", lineHeight: "1.6rem" }}>
        •
      </Box>
      <Box component="div" sx={{ flex: 1, lineHeight: 1.6, minHeight: "1.5em" }}>
        {children}
      </Box>
    </Box>
  );
}

function Numbered({ attrs, children }: { attrs: Record<string, unknown>; children: ReactNode }) {
  // Increment the CSS counter declared on the editor root; the marker renders
  // itself via `::before` with `counter()` for visual numbering that recomputes
  // correctly regardless of reordering.
  return (
    <Box
      component="div"
      {...attrs}
      sx={{
        display: "flex",
        alignItems: "flex-start",
        gap: 1,
        py: 0.25,
        counterIncrement: "nb",
        "&:first-of-type": { counterReset: "nb" },
      }}
    >
      <Box
        component="span"
        sx={{
          fontSize: "0.95rem",
          lineHeight: "1.6rem",
          "&::before": { content: "counter(nb) '.'" },
        }}
      />
      <Box component="div" sx={{ flex: 1, lineHeight: 1.6, minHeight: "1.5em" }}>
        {children}
      </Box>
    </Box>
  );
}

function Todo({
  attrs,
  children,
  element,
  onToggleChecked,
}: {
  attrs: Record<string, unknown>;
  children: ReactNode;
  element: BlockElement;
  onToggleChecked?: (blockId: string, checked: boolean) => void;
}) {
  const checked = Boolean((element as unknown as { content?: TodoContent }).content?.checked);
  return (
    <Box component="div" {...attrs} sx={{ display: "flex", alignItems: "flex-start", gap: 1, py: 0.25 }}>
      <Checkbox
        size="small"
        checked={checked}
        onChange={(_, c) => onToggleChecked?.(element.blockId, c)}
        sx={{ p: 0.5, mt: "-0.1em" }}
        aria-label="toggle todo"
      />
      <Box component="div" sx={{ flex: 1, lineHeight: 1.6, minHeight: "1.5em" }}>
        {children}
      </Box>
    </Box>
  );
}

function Toggle({ attrs, children }: { attrs: Record<string, unknown>; children: ReactNode }) {
  return (
    <Box component="div" {...attrs} sx={{ display: "flex", alignItems: "flex-start", gap: 1, py: 0.25 }}>
      <Box component="span" sx={{ fontSize: "0.8em", mt: "0.35em", cursor: "pointer" }}>
        ▸
      </Box>
      <Box component="div" sx={{ flex: 1, lineHeight: 1.6, minHeight: "1.5em" }}>
        {children}
      </Box>
    </Box>
  );
}

function Quote({ attrs, children }: { attrs: Record<string, unknown>; children: ReactNode }) {
  const theme = useTheme<Theme>();
  return (
    <Box
      component="blockquote"
      {...attrs}
      sx={{
        borderLeft: `3px solid ${theme.palette.divider}`,
        pl: 2,
        my: 1,
        color: "text.secondary",
        fontStyle: "italic",
        lineHeight: 1.6,
        minHeight: "1.5em",
      }}
    >
      {children}
    </Box>
  );
}

function Code({ attrs, children }: { attrs: Record<string, unknown>; children: ReactNode }) {
  return (
    <Paper
      component="pre"
      variant="outlined"
      {...attrs}
      sx={{
        p: 1.5,
        my: 1,
        fontFamily: "monospace",
        fontSize: "0.875rem",
        whiteSpace: "pre-wrap",
        overflowX: "auto",
        lineHeight: 1.5,
      }}
    >
      {children}
    </Paper>
  );
}

function Divider({ attrs }: { attrs: Record<string, unknown> }) {
  const theme = useTheme<Theme>();
  return (
    <Box
      component="hr"
      {...attrs}
      contentEditable={false}
      sx={{
        border: "none",
        borderTop: `1px solid ${theme.palette.divider}`,
        my: 2,
        height: 0,
      }}
    />
  );
}

const lineStyle = { py: 0.25, lineHeight: 1.6, minHeight: "1.5em" };
