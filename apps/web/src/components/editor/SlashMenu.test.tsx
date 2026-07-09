// SlashMenu: el menú de slash commands. Tests cubren render del menú
// filtrable y selección por click.

import { describe, it, expect, vi } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import { SlashMenu } from "./SlashMenu";
import { moveActive } from "./slashUtils";
import { BLOCK_TYPES } from "@notion/shared";

const anchor = { x: 10, y: 10 };

describe("SlashMenu", () => {
  it("renders all block types when query is empty", () => {
    render(<SlashMenu query="" anchor={anchor} onPick={() => {}} onClose={() => {}} />);
    // Each block type label appears once.
    expect(screen.getByText(/Heading 1/)).toBeInTheDocument();
    expect(screen.getByText(/Bulleted list/)).toBeInTheDocument();
    expect(screen.getByText(/To-do/)).toBeInTheDocument();
  });

  it("filters by the query (matches label/type)", () => {
    render(<SlashMenu query="head" anchor={anchor} onPick={() => {}} onClose={() => {}} />);
    expect(screen.getByText(/Heading 1/)).toBeInTheDocument();
    expect(screen.queryByText(/Bulleted list/)).not.toBeInTheDocument();
  });

  it("clicking an option calls onPick with the block type", () => {
    const onPick = vi.fn();
    render(<SlashMenu query="" anchor={anchor} onPick={onPick} onClose={() => {}} />);
    fireEvent.click(screen.getByText(/To-do/));
    expect(onPick).toHaveBeenCalledWith("todo");
  });

  it("shows No result when query matches nothing", () => {
    render(<SlashMenu query="zzz" anchor={anchor} onPick={() => {}} onClose={() => {}} />);
    expect(screen.getByText(/No result/i)).toBeInTheDocument();
  });

  it("renders nothing when anchor is null", () => {
    const { container } = render(
      <SlashMenu query="" anchor={null} onPick={() => {}} onClose={() => {}} />,
    );
    expect(container.firstChild).toBeNull();
  });
});

describe("moveActive", () => {
  it("wraps forward past the end", () => {
    expect(moveActive(3, 2, 1)).toBe(0);
  });
  it("wraps backward past the start", () => {
    expect(moveActive(3, 0, -1)).toBe(2);
  });
  it("returns 0 for empty list", () => {
    expect(moveActive(0, 0, 1)).toBe(0);
  });
  it("moves within bounds", () => {
    expect(moveActive(5, 1, 1)).toBe(2);
  });
  void BLOCK_TYPES;
});
