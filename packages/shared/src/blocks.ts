// Block type catalogue for the Notion-style editor.
// Mirrors the discriminated union of block models on the backend.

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

export type RichTextSpan = {
  text: string;
  bold?: boolean;
  italic?: boolean;
  underline?: boolean;
  code?: boolean;
};

export type BlockContent =
  | { type: "paragraph"; rich_text: RichTextSpan[] }
  | { type: "heading1"; rich_text: RichTextSpan[] }
  | { type: "heading2"; rich_text: RichTextSpan[] }
  | { type: "heading3"; rich_text: RichTextSpan[] }
  | { type: "bullet_list"; rich_text: RichTextSpan[] }
  | { type: "numbered_list"; rich_text: RichTextSpan[] }
  | { type: "todo"; rich_text: RichTextSpan[]; checked: boolean }
  | { type: "toggle"; rich_text: RichTextSpan[]; collapsed: boolean }
  | { type: "quote"; rich_text: RichTextSpan[] }
  | { type: "code"; rich_text: RichTextSpan[]; language: string | null }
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
