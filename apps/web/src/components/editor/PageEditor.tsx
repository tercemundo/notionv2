// PageEditor: el editor por bloques estilo Notion (sección 10).
//
// Mantiene una lista de bloques (uno por cada nodo top-level del Slate
// `editor.children`), sincronizándolos con el backend vía React Query.
//
// Comportamientos MVP:
//   - Carga inicial: `useBlocks(pageId)` → Slate `editor.children`.
//   - Edición: el usuario escribe; persistimos el contenido modificado con
//     un debounce de 500ms vía `PATCH /api/blocks/{id}` (`usePersistBlocks`).
//   - Enter en un bloque no-vacío: crea un nuevo bloque paragraph después
//     del actual y mueve el cursor ahí (POST asíncrono; el id real llega
//     tras el refetch y se reconcilia con `reconcileIds`).
//   - Enter en un bloque vacío de tipo list/todo: convierte a paragraph.
//   - Backspace en un bloque vacío: elimina ese bloque (DELETE) y mueve el
//     cursor al anterior.
//   - Slash commands: menú popover filtrable al teclear `/` en el inicio de
//     un bloque; flecha arriba/abajo navega, Enter/Tab selecciona, Esc cierra.
//   - Atajos markdown al inicio del bloque: `# ` h1, `## ` h2, `- ` bullet,
//     `[] ` todo, `> ` toggle, `" ` quote, ``` ``` ``` code.
//   - Inline marks: Cmd/Ctrl+B/I y Ctrl+` activan bold/italic/code (con
//     `withHistory` habilitado para undo/redo).

import { useCallback, useEffect, useMemo, useState } from "react";
import { Box, CircularProgress, Typography } from "@mui/material";
import {
  createEditor,
  Editor,
  Element as SlateElement,
  Transforms,
  type NodeEntry,
} from "slate";
import { Slate, Editable, withReact } from "slate-react";
import { withHistory } from "slate-history";
import {
  DndContext,
  PointerSensor,
  useSensor,
  useSensors,
  closestCenter,
  type DragEndEvent,
} from "@dnd-kit/core";
import { SortableContext, verticalListSortingStrategy } from "@dnd-kit/sortable";
import type { BlockType, UUID } from "@notion/shared";
import { BLOCK_TYPES, BLOCK_TYPE_META } from "@notion/shared";
import { useBlocks, useCreateBlock, useUpdateBlock, useDeleteBlock, useMoveBlock } from "@/hooks/useBlocks";
import { BlockSortable } from "./BlockSortable";
import { Leaf } from "./Leaf";
import { SlashMenu } from "./SlashMenu";
import { maybeApplyMarkdownShortcut, toggleMark } from "./shortcuts";
import { usePersistBlocks } from "./usePersistBlocks";
import {
  blocksToSlate,
  blockText,
  isBlockElement,
  makeBlock,
  type BlockElement,
} from "@/lib/slate";

type Props = { pageId: UUID };

export function PageEditor({ pageId }: Props) {
  const editor = useMemo(() => withHistory(withReact(createEditor())), []);
  const list = useBlocks(pageId);
  const createBlock = useCreateBlock(pageId);
  const updateBlock = useUpdateBlock(pageId);
  const deleteBlock = useDeleteBlock(pageId);
  const moveBlock = useMoveBlock(pageId);

  const [value, setValue] = useState<BlockElement[]>(() => [makeBlock("paragraph", "")]);
  const [loadedFor, setLoadedFor] = useState<UUID | null>(null);
  const [slash, setSlash] = useState<{ query: string; anchor: { x: number; y: number } } | null>(null);
  const [slashIdx, setSlashIdx] = useState(0);

  // dnd-kit: require a small pointer move before activation so clicks on the
  // handle (or inside the block) don't accidentally start a drag.
  const sensors = useSensors(useSensor(PointerSensor, { activationConstraint: { distance: 5 } }));

  // ---- Carga inicial desde el backend ------------------------------------
  useEffect(() => {
    if (list.data && loadedFor !== pageId) {
      const slate = list.data.length > 0 ? blocksToSlate(list.data) : [makeBlock("paragraph", "")];
      editor.children = slate as never;
      editor.onChange();
      setValue(slate);
      setLoadedFor(pageId);
    }
  }, [list.data, pageId, loadedFor, editor]);

  // ---- Reconciliación de ids tras createBlock ----------------------------
  // El POST devuelve el bloque con id real; el refetch trae ese bloque
  // extra. Bustamos nuestro Slate block con blockId="" + mismo tipo/texto
  // y le asignamos el id real.
  useEffect(() => {
    if (!list.data || loadedFor !== pageId) return;
    let changed = false;
    for (const node of editor.children) {
      if (isBlockElement(node) && node.blockId === "") {
        const match = list.data.find((b) => {
          if (b.type !== node.type) return false;
          const c = b.content as { text?: unknown; source?: unknown };
          const t = b.type === "code" ? (c.source ?? "") : c.text ?? "";
          return t === blockText(node) && b.parent_block_id === null;
        });
        // Only match the FIRST unmatched backend block to avoid double-assignment.
        if (match) {
          (node as BlockElement & { blockId: string }).blockId = match.id;
          changed = true;
        }
      }
    }
    if (changed) setValue([...(editor.children as BlockElement[])]);
  }, [list.data, loadedFor, pageId, editor]);

  // ---- Persistencia debounced por bloque --------------------------------
  const updateFn = useCallback(
    (args: { blockId: string; payload: { content: Record<string, unknown> } }) =>
      updateBlock.mutate(args),
    [updateBlock],
  );
  usePersistBlocks(value, updateFn);

  // ---- Drag end handler (dnd-kit) -------------------------------------
  const onDragEnd = (e: DragEndEvent) => {
    const { active, over } = e;
    if (!over || active.id === over.id) return;
    const fromIndex = value.findIndex((b) => b.blockId === active.id);
    const toIndex = value.findIndex((b) => b.blockId === over.id);
    if (fromIndex === -1 || toIndex === -1) return;
    // Notion-like contract: dropping A onto B puts A *before* B. We use
    // before_id so the backend computes a position between the prev block
    // of B and B itself (fractional).
    const blockId = String(active.id);
    const targetId = String(over.id);
    // Reorder Slate immediately (optimistic).
    Transforms.moveNodes(editor, { at: [fromIndex], to: [toIndex] });
    setValue([...(editor.children as BlockElement[])]);
    moveBlock.mutate({ blockId, payload: { before_id: targetId } });
  };

  // ---- Renderers --------------------------------------------------------
  const renderElement = useCallback(
    (props: { element: SlateElement; children: React.ReactNode; attributes: Record<string, unknown> }) => {
      if (isBlockElement(props.element)) {
        return (
          <BlockSortable element={props.element} attributes={props.attributes}>
            {props.children}
          </BlockSortable>
        );
      }
      return <span {...props.attributes}>{props.children}</span>;
    },
    [],
  );
  const renderLeaf = useCallback(
    (props: { leaf: object; children: React.ReactNode; attributes: Record<string, unknown> }) => (
      <Leaf leaf={props.leaf as never} attributes={props.attributes}>{props.children}</Leaf>
    ),
    [],
  );

  // ---- Crear bloque paragraph tras Enter --------------------------------
  const insertParagraphAfter = (atRootIndex: number) => {
    Transforms.insertNodes(editor, makeBlock("paragraph", ""), {
      at: [atRootIndex + 1],
      select: true,
    });
    // Persist the new block to the backend (append → server computes position).
    createBlock.mutate({
      type: "paragraph",
      content: { text: "" },
      parent_block_id: null,
    });
    void loadedFor; // reconciled via effect above
  };

  // ---- Keydown handler --------------------------------------------------
  const onKeyDown = (e: React.KeyboardEvent<HTMLDivElement>) => {
    // Inline marks (Cmd/Ctrl+B, +I, +`)
    if (e.metaKey || e.ctrlKey) {
      const k = e.key.toLowerCase();
      if (k === "b") { e.preventDefault(); toggleMark(editor, "bold"); return; }
      if (k === "i") { e.preventDefault(); toggleMark(editor, "italic"); return; }
      if (e.key === "`") { e.preventDefault(); toggleMark(editor, "code"); return; }
    }

    // Slash menu navigation: only when menu is open.
    if (slash) {
      const count = slashCount(slash.query);
      if (e.key === "ArrowDown") { e.preventDefault(); if (count) setSlashIdx((i) => (i + 1) % count); return; }
      if (e.key === "ArrowUp") { e.preventDefault(); if (count) setSlashIdx((i) => (i - 1 + count) % count); return; }
      if (e.key === "Enter" || e.key === "Tab") {
        e.preventDefault();
        const opts = slashTypes(slash.query);
        const choice = opts[slashIdx] ?? opts[0];
        if (choice) applySlashChoice(editor, choice, setSlash);
        return;
      }
      if (e.key === "Escape") { e.preventDefault(); setSlash(null); return; }
    }

    // Enter behavior
    if (e.key === "Enter" && !e.shiftKey) {
      const match = currentBlock(editor);
      if (!match) return;
      const block = match[0];
      const path = match[1];
      const text = blockText(block);
      // If empty + non-paragraph → convert to paragraph (like Notion's "Enter to exit list").
      if (text === "" && block.type !== "paragraph" && block.type !== "divider") {
        e.preventDefault();
        Transforms.setNodes(editor, { type: "paragraph" } as never, { at: path });
        return;
      }
      // divider: don't split; insert paragraph after it.
      if (block.type === "divider") {
        e.preventDefault();
        insertParagraphAfter(path[0]);
        return;
      }
      // Otherwise: split into a new paragraph.
      e.preventDefault();
      insertParagraphAfter(path[0]);
      return;
    }

    // Backspace at start of empty block → delete it.
    if (e.key === "Backspace") {
      const match = currentBlock(editor);
      if (!match) return;
      const block = match[0];
      const path = match[1];
      if (blockText(block) === "" && editor.children.length > 1) {
        e.preventDefault();
        const id = block.blockId;
        Transforms.removeNodes(editor, { at: path });
        if (id) deleteBlock.mutate(id);
        // Move caret to end of previous block.
        const prev = path[0] - 1;
        if (prev >= 0) Transforms.select(editor, Editor.end(editor, [prev]));
        return;
      }
      // Backspace at start of non-empty block: try markdown-shortcut reversal
      // is not added; just let Slate handle.
    }

    // `/` opens the slash menu (at block start or after space).
    if (e.key === "/") {
      const match = currentBlock(editor);
      if (!match) return;
      const text = blockText(match[0]);
      if (text.length === 0 || /[ ]$/.test(text)) {
        // Defer reading the caret rect until the `/` is in the DOM.
        setTimeout(() => {
          const sel = window.getSelection();
          const range = sel?.getRangeAt(0);
          if (range) {
            const r = range.getBoundingClientRect();
            setSlash({ query: "", anchor: { x: r.left, y: r.bottom + 4 } });
            setSlashIdx(0);
          }
        }, 0);
      }
    }
  };

  // Re-aplicar atajos markdown después de escribir un espacio en el inicio.
  // Nota: el handler de abajo solo firea cuando el texto cambia; para no
  // competir con el default, usamos un approach simple en `onChange`.
  const onChange = (nv: BlockElement[]) => {
    setValue(nv);
    // Slash menu query update.
    if (slash) {
      const match = currentBlock(editor);
      if (!match) return;
      const text = blockText(match[0]);
      const idx = text.indexOf("/");
      if (idx === -1) {
        setSlash(null);
      } else {
        const q = text.slice(idx + 1);
        setSlash((s) => (s ? { ...s, query: q } : s));
      }
      return;
    }
    // Markdown shortcuts: after the user adds a space at block start, try to match.
    maybeApplyMarkdownShortcut(editor);
  };

  if (list.isLoading) {
    return (
      <Box sx={{ py: 4, textAlign: "center" }}>
        <CircularProgress size={20} />
      </Box>
    );
  }
  if (list.isError) {
    return (
      <Typography color="error">Could not load blocks for this page.</Typography>
    );
  }

  const isEmpty =
    value.length === 1 && isBlockElement(value[0] as BlockElement) && blockText(value[0] as BlockElement) === "";

  return (
    <Box sx={{ minHeight: 200, position: "relative" }}>
      <DndContext
        sensors={sensors}
        collisionDetection={closestCenter}
        onDragEnd={onDragEnd}
      >
        <SortableContext
          items={value.filter((b) => b.blockId !== "").map((b) => b.blockId)}
          strategy={verticalListSortingStrategy}
        >
          <Slate editor={editor} initialValue={value} onChange={(nv) => onChange(nv as BlockElement[])}>
            <Editable
              spellCheck
              autoFocus
              onKeyDown={onKeyDown}
              renderElement={renderElement}
              renderLeaf={renderLeaf}
              style={{ padding: 0, outline: "none", counterReset: "nb" }}
            />
          </Slate>
        </SortableContext>
      </DndContext>

      {slash && (
        <SlashMenu
          query={slash.query}
          anchor={slash.anchor}
          activeIdx={slashIdx}
          onPick={(type) => applySlashChoice(editor, type, setSlash)}
          onClose={() => setSlash(null)}
        />
      )}

      {isEmpty && !slash && (
        <Typography color="text.secondary" sx={{ mt: 1, pointerEvents: "none", fontSize: 14 }}>
          Type `/` for commands, `#` for headings, `-` for a list…
        </Typography>
      )}
    </Box>
  );

  // ---- local state for slash index lives in the function body ------------
  // (definitions after return are hoisted; we use refs to track index)
}

// ---- Slash helpers (module-level, pure) --------------------------------

/** Devuelve el BlockElement en el caret actual (o null si no hay selección). */
function currentBlock(editor: Editor): NodeEntry<BlockElement> | null {
  if (!editor.selection) return null;
  const [match] = Editor.nodes(editor, {
    match: (n) => Editor.isBlock(editor, n as unknown as SlateElement),
  });
  if (!match) return null;
  return [match[0] as unknown as BlockElement, match[1]] as NodeEntry<BlockElement>;
}

/** Count of slash options matching the current query (used to wrap indexing). */
function slashCount(query: string): number {
  return slashTypes(query).length;
}

/** Filtered block types by the user's slash query. */
function slashTypes(query: string): BlockType[] {
  const q = query.toLowerCase();
  if (!q) return BLOCK_TYPES;
  return BLOCK_TYPE_META.filter((m) =>
    m.label.toLowerCase().includes(q) ||
    m.type.toLowerCase().includes(q) ||
    (m.shortcut ?? "").toLowerCase().includes(q),
  ).map((m) => m.type);
}

/** Apply the chosen block type from the slash menu: remove the `/query` text
 * from the current block and set its type. */
function applySlashChoice(
  editor: Editor,
  type: BlockType,
  setSlash: (s: null) => void,
) {
  const match = currentBlock(editor);
  if (!match) return;
  const [block, path] = match;
  // Replace the block type and clear its text (the `/query`).
  Transforms.setNodes(editor, { type } as never, { at: path });
  if ((block.children?.length ?? 0) > 0) {
    Transforms.delete(editor, {
      at: {
        anchor: Editor.start(editor, path),
        focus: Editor.end(editor, path),
      },
    });
  }
  setSlash(null);
}
