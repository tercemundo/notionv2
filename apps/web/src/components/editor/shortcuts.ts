// Markdown-style shortcione plugins for Slate.
//
// On `keydown` at the start of a block (caret just typed, no selection yet),
// we pattern-match the leading prefix to flip the block's type. This is the
// same UX as Notion: typing `# ` → h1, `## ` → h2, `- ` → bullet, etc.

import { Editor, Transforms, Range, Element as SlateElement } from "slate";
import type { BlockType } from "@notion/shared";

/** Pairs of (prefix, blockType) checked in insertion order at block start. */
const PREFIX_RULES: { prefix: string; type: BlockType }[] = [
  { prefix: "# ", type: "heading1" },
  { prefix: "## ", type: "heading2" },
  { prefix: "### ", type: "heading3" },
  { prefix: "- ", type: "bullet_list" },
  { prefix: "* ", type: "bullet_list" },
  { prefix: "1. ", type: "numbered_list" },
  { prefix: "[] ", type: "todo" },
  { prefix: "[ ] ", type: "todo" },
  { prefix: "> ", type: "toggle" },
  { prefix: '" ', type: "quote" },
  { prefix: "``` ", type: "code" },
];

/**
 * If the block at the current selection starts with one of the markdown
 * prefixes, convert the block to the matching type, remove the prefix, and
 * return true (caller should stop the event); otherwise return false.
 *
 * The caller passes the freshly typed character already in `editor` (Slate
 * applies the keystroke before the keydown handler runs by default; but to
 * be safe we re-read the text live).
 */
export function maybeApplyMarkdownShortcut(editor: Editor): boolean {
  if (!editor.selection || !Range.isCollapsed(editor.selection)) return false;
  const [match] = Editor.nodes(editor, {
    match: (n) => Editor.isBlock(editor, n as unknown as SlateElement),
  });
  if (!match) return false;
  const block = match[0] as SlateElement & { blockId?: string };
  const path = match[1];
  const text = Editor.string(editor, path);
  for (const rule of PREFIX_RULES) {
    if (text.startsWith(rule.prefix)) {
      const after = text.slice(rule.prefix.length);
      Transforms.removeNodes(editor, { at: path });
      // Insert a fresh block with the proper type carrying the leftover text.
      Transforms.insertNodes(
        editor,
        {
          type: rule.type,
          blockId: block.blockId ?? "",
          children: [{ text: after }],
        } as unknown as SlateElement,
        { at: path },
      );
      return true;
    }
  }
  return false;
}

/**
 * Toggle a markdown-style mark (bold/italic/code) for the active selection
 * when the user presses Cmd/Ctrl+B / +I / +` (handled in PageEditor).
 */
export function toggleMark(editor: Editor, mark: "bold" | "italic" | "code" | "underline") {
  const marks = Editor.marks(editor) as Record<string, boolean> | null;
  const isActive = marks?.[mark] === true;
  if (isActive) {
    Editor.removeMark(editor, mark);
  } else {
    Editor.addMark(editor, mark, true);
  }
}
