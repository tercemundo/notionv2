// `usePersistBlocks` tests: verifies the debounce behavior + per-block
// snapshotting. We drive the hook with `renderHook` and fake timers.

import { describe, it, expect, beforeEach, vi, afterEach } from "vitest";
import { renderHook, act } from "@testing-library/react";
import { usePersistBlocks } from "./usePersistBlocks";
import { makeBlock, type BlockElement } from "@/lib/slate";

describe("usePersistBlocks", () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });
  afterEach(() => {
    vi.useRealTimers();
  });

  it("does not fire update on first appearance (loads from backend)", () => {
    const update = vi.fn();
    const block = makeBlock("paragraph", "b1") as BlockElement;
    block.children = [{ text: "hello" }];
    const { rerender } = renderHook(({ value }) => usePersistBlocks(value, update), {
      initialProps: { value: [block] },
    });
    // Allow effects to flush.
    act(() => {
      vi.advanceTimersByTime(1000);
    });
    expect(update).not.toHaveBeenCalled();

    // Mutate the block → should fire after debounce.
    const next = makeBlock("paragraph", "b1") as BlockElement;
    next.children = [{ text: "hello world" }];
    rerender({ value: [next] });
    act(() => {
      vi.advanceTimersByTime(600);
    });
    expect(update).toHaveBeenCalledTimes(1);
    expect(update).toHaveBeenCalledWith({
      blockId: "b1",
      payload: { content: { type: "paragraph", text: "hello world" } },
    });
  });

  it("resets the debounce when new edits arrive", () => {
    const update = vi.fn();
    const b = makeBlock("paragraph", "b1") as BlockElement;
    b.children = [{ text: "x" }];
    const { rerender } = renderHook(({ value }) => usePersistBlocks(value, update), {
      initialProps: { value: [b] },
    });
    // First load snapshot settles.
    act(() => vi.advanceTimersByTime(1000));
    expect(update).not.toHaveBeenCalled();

    // Three rapid edits within the debounce window → only one persist call.
    for (const t of ["a", "ab", "abc"]) {
      const n = makeBlock("paragraph", "b1") as BlockElement;
      n.children = [{ text: t }];
      rerender({ value: [n] });
      act(() => vi.advanceTimersByTime(200));
    }
    act(() => vi.advanceTimersByTime(600));
    expect(update).toHaveBeenCalledTimes(1);
    expect(update).toHaveBeenCalledWith({
      blockId: "b1",
      payload: { content: { type: "paragraph", text: "abc" } },
    });
  });

  it("skips blocks without a backend id (POST pending)", () => {
    const update = vi.fn();
    const b = makeBlock("paragraph", "") as BlockElement;
    b.children = [{ text: "x" }];
    renderHook(() => usePersistBlocks([b], update));
    act(() => vi.advanceTimersByTime(1000));
    expect(update).not.toHaveBeenCalled();
  });
});
