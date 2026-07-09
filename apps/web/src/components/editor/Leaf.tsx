// Renders Slate text leaves with their inline marks (bold/italic/code).

import type { ReactNode } from "react";
import { Box } from "@mui/material";
import { Text } from "slate";

export type MarkLeaf = Text & {
  bold?: boolean;
  italic?: boolean;
  underline?: boolean;
  code?: boolean;
};

export function Leaf({
  leaf,
  children,
  attributes,
}: {
  leaf: MarkLeaf;
  children: ReactNode;
  attributes: Record<string, unknown>;
}) {
  let out: ReactNode = children;
  if (leaf.bold) out = <strong>{out}</strong>;
  if (leaf.italic) out = <em>{out}</em>;
  if (leaf.underline) out = <u>{out}</u>;
  if (leaf.code) {
    out = (
      <Box component="code" sx={{ fontFamily: "monospace", bgcolor: "action.hover", px: 0.25, borderRadius: 0.5, fontSize: "0.9em" }}>
        {out}
      </Box>
    );
  }
  return (
    <span {...attributes}>
      {out}
    </span>
  );
}
