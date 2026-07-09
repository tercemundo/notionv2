// Block type catalogue for the Notion-style editor.
//
// IMPORTANT: the backend (apps/api/app/domains/blocks/schemas.py) persists
// `content` as a *flat* object with a single plain-text string plus a few
// optional flags per type (`checked`, `collapsed`, `language`, `source`).
// It does NOT store structured rich-text runs. The frontend's Slate editor
// keeps richer inline formatting (bold/italic/code) in memory while editing,
// but on persist the editor serializes to the plain `text` field below — so
// inline marks are ephemeral in the MVP (they don't survive a reload).
// A future backend revision can extend `content` with `rich_text` runs
// without breaking reads.

export type BlockType =
  | "paragraph"
  | "heading1"
  | "heading2"
  | "heading3"
  | "bullet_list"
  | "numbered_list"
  | "todo"
  | "toggle"
  | "quote"
  | "code"
  | "divider";

/**
 * Inline formatting marks the Slate editor tracks in memory for the active
 * block. These do NOT round-trip through the backend in the MVP (see file
 * header): only plain `text` is persisted.
 */
export type RichTextSpan = {
  text: string;
  bold?: boolean;
  italic?: boolean;
  underline?: boolean;
  code?: boolean;
};

export type ParagraphContent = { text: string };
export type HeadingContent = { text: string };
export type ListContent = { text: string };
export type QuoteContent = { text: string };
export type TodoContent = { text: string; checked: boolean };
export type ToggleContent = { text: string; collapsed: boolean };
export type CodeContent = { language: string; source: string };
export type DividerContent = Record<string, never>;

/** Discriminated union mirroring the backend `TYPE_CONTENT_SCHEMAS`. */
export type BlockContent =
  | (ParagraphContent & { type: "paragraph" })
  | (HeadingContent & { type: "heading1" })
  | (HeadingContent & { type: "heading2" })
  | (HeadingContent & { type: "heading3" })
  | (ListContent & { type: "bullet_list" })
  | (ListContent & { type: "numbered_list" })
  | (TodoContent & { type: "todo" })
  | (ToggleContent & { type: "toggle" })
  | (QuoteContent & { type: "quote" })
  | (CodeContent & { type: "code" })
  | { type: "divider" };

export const BLOCK_TYPES: BlockType[] = [
  "paragraph",
  "heading1",
  "heading2",
  "heading3",
  "bullet_list",
  "numbered_list",
  "todo",
  "toggle",
  "quote",
  "code",
  "divider",
];

/** Default empty `content` for a freshly created block of the given type. */
export function defaultContentFor(type: BlockType): BlockContent {
  switch (type) {
    case "paragraph":
      return { type: "paragraph", text: "" };
    case "heading1":
      return { type: "heading1", text: "" };
    case "heading2":
      return { type: "heading2", text: "" };
    case "heading3":
      return { type: "heading3", text: "" };
    case "bullet_list":
      return { type: "bullet_list", text: "" };
    case "numbered_list":
      return { type: "numbered_list", text: "" };
    case "todo":
      return { type: "todo", text: "", checked: false };
    case "toggle":
      return { type: "toggle", text: "", collapsed: false };
    case "quote":
      return { type: "quote", text: "" };
    case "code":
      return { type: "code", language: "plaintext", source: "" };
    case "divider":
      return { type: "divider" };
  }
}

/**
 * Human-readable label + (optional) shortcut hint for the slash-command menu.
 */
export type BlockTypeMeta = {
  type: BlockType;
  label: string;
  hint?: string;
  shortcut?: string;
  icon: string;
};

export const BLOCK_TYPE_META: BlockTypeMeta[] = [
  { type: "paragraph", label: "Text", icon: "📝", shortcut: "text" },
  { type: "heading1", label: "Heading 1", icon: "H₁", shortcut: "# " },
  { type: "heading2", label: "Heading 2", icon: "H₂", shortcut: "## " },
  { type: "heading3", label: "Heading 3", icon: "H₃", shortcut: "### " },
  { type: "bullet_list", label: "Bulleted list", icon: "•", shortcut: "- " },
  { type: "numbered_list", label: "Numbered list", icon: "1.", shortcut: "1. " },
  { type: "todo", label: "To-do", icon: "☐", shortcut: "[] " },
  { type: "toggle", label: "Toggle", icon: "▸", shortcut: "> " },
  { type: "quote", label: "Quote", icon: "❝", shortcut: '" ' },
  { type: "code", label: "Code", icon: "</>", shortcut: "``` " },
  { type: "divider", label: "Divider", icon: "—" },
];
