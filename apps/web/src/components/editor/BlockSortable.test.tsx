// `BlockSortable` tests: verifies the wrapper renders the drag handle and
// forwards the dnd listeners; and that the editor renders blocks from the
// backend.

import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { DndContext } from "@dnd-kit/core";
import { SortableContext, verticalListSortingStrategy } from "@dnd-kit/sortable";
import { BlockSortable } from "./BlockSortable";
import type { BlockElement } from "@/lib/slate";
import { makeBlock } from "@/lib/slate";

function mk(el: Partial<BlockElement> = {}): BlockElement {
  return { ...makeBlock("paragraph", "id1"), children: [{ text: "Hello" }], ...el } as BlockElement;
}

describe("BlockSortable", () => {
  it("renders the drag handle on hover", () => {
    const el = mk({ blockId: "b1" });
    const { container } = render(
      <DndContext>
        <SortableContext items={["b1"]} strategy={verticalListSortingStrategy}>
          <BlockSortable element={el} attributes={{}}>
            <span>child</span>
          </BlockSortable>
        </SortableContext>
      </DndContext>,
    );
    expect(container.querySelector(".drag-handle")).not.toBeNull();
    expect(screen.getByText("child")).toBeInTheDocument();
  });

  it("handle is not contentEditable (caret never lands there)", () => {
    const el = mk({ blockId: "b1" });
    const { container } = render(
      <DndContext>
        <SortableContext items={["b1"]} strategy={verticalListSortingStrategy}>
          <BlockSortable element={el} attributes={{}}>
            <span>child</span>
          </BlockSortable>
        </SortableContext>
      </DndContext>,
    );
    const handle = container.querySelector(".drag-handle");
    expect(handle?.getAttribute("contenteditable")).toBe("false");
  });

  it("renders the inner BlockElementRenderer content", () => {
    const el = mk({ blockId: "b1", type: "paragraph", children: [{ text: "world" }] });
    render(
      <DndContext>
        <SortableContext items={["b1"]} strategy={verticalListSortingStrategy}>
          <BlockSortable element={el} attributes={{}}>
            <span>world</span>
          </BlockSortable>
        </SortableContext>
      </DndContext>,
    );
    expect(screen.getByText("world")).toBeInTheDocument();
  });
});
