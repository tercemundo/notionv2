"""Pydantic schemas for the `blocks` domain.

The MVP block types are: paragraph, heading1-3, bullet_list, numbered_list,
todo, toggle, quote, code, divider. Each type declares a typed `content`
shape; the router validates `content` against the schema declared for the
block's `type` to keep a single source of truth for what a block can carry.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

BlockType = Literal[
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
]

ALL_BLOCK_TYPES: tuple[str, ...] = (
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
)


# ---- Content shape per block type ---------------------------------------


class _TextContent(BaseModel):
    """Common text payload: a single rich-text string for the MVP.

    The frontend's Slate editor stores richer structures internally; the
    backend only persists a plain string for now to keep the contract simple
    and avoid coupling to Slate's node shape. A future revision can extend
    `content` with structured runs without breaking reads.
    """

    model_config = ConfigDict(extra="forbid")

    text: str = Field(default="", max_length=100_000)


class ParagraphContent(_TextContent):
    pass


class HeadingContent(_TextContent):
    pass


class ListContent(_TextContent):
    pass


class QuoteContent(_TextContent):
    pass


class TodoContent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str = Field(default="", max_length=100_000)
    checked: bool = False


class ToggleContent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str = Field(default="", max_length=100_000)
    # `collapsed` indicates whether the toggle's children are hidden in the
    # UI; the children themselves are independent blocks (parent_block_id).
    collapsed: bool = False


class CodeContent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    language: str = Field(default="plaintext", max_length=64)
    source: str = Field(default="", max_length=1_000_000)


class DividerContent(BaseModel):
    """Divider blocks have no payload; content is an empty object."""

    model_config = ConfigDict(extra="forbid")


TYPE_CONTENT_SCHEMAS: dict[str, type[BaseModel]] = {
    "paragraph": ParagraphContent,
    "heading1": HeadingContent,
    "heading2": HeadingContent,
    "heading3": HeadingContent,
    "bullet_list": ListContent,
    "numbered_list": ListContent,
    "todo": TodoContent,
    "toggle": ToggleContent,
    "quote": QuoteContent,
    "code": CodeContent,
    "divider": DividerContent,
}


# ---- Block payloads ------------------------------------------------------


class BlockCreate(BaseModel):
    """Payload to create a block.

    `content` is validated against the schema declared for `type` by the
    router (we cannot enforce a discriminated union here without duplicating
    the per-type content schemas as nested models).
    """

    type: BlockType
    content: dict[str, object] = Field(default_factory=dict)
    parent_block_id: str | None = None
    # `position` is optional and usually assigned by the server (append).
    position: float | None = None

    @model_validator(mode="after")
    def _validate_content_for_type(self) -> BlockCreate:
        schema = TYPE_CONTENT_SCHEMAS.get(self.type)
        if schema is None:  # pragma: no cover — BlockType already constrains this
            raise ValueError(f"Unknown block type: {self.type}")
        # Validate and coerce to the typed shape; keep the cleaned dict so
        # downstream code can rely on the expected keys.
        cleaned = schema.model_validate(self.content).model_dump()
        self.content = cleaned
        return self


class BlockUpdate(BaseModel):
    """Payload to patch a block's content and/or type.

    When `type` changes, `content` is re-validated against the new schema.
    """

    type: BlockType | None = None
    content: dict[str, object] | None = None

    @model_validator(mode="after")
    def _validate_content_if_present(self) -> BlockUpdate:
        if self.type is None and self.content is None:
            return self
        effective_type = self.type
        if effective_type is None:
            # Caller must pass content with the existing block's type in mind;
            # we cannot validate without the type. Server-side we validate in
            # the router using the persisted block's type.
            return self
        schema = TYPE_CONTENT_SCHEMAS.get(effective_type)
        if schema is None:  # pragma: no cover
            raise ValueError(f"Unknown block type: {effective_type}")
        if self.content is not None:
            self.content = schema.model_validate(self.content).model_dump()
        return self


class BlockMove(BaseModel):
    """Payload to reorder/repalce parent of a block.

    Omitting / nulling `parent_block_id` makes the block a root block of the
    page. `before_id` and `after_id` allow fractional indexing: if both are
    None the block is moved to the end; if only `before_id` is set the block
    is moved before that block; etc. To keep the API simple, we accept at
    most one of `position` (absolute) / `before_id` / `after_id` and compute
    the new `position` server-side.
    """

    parent_block_id: str | None = None
    before_id: str | None = None
    after_id: str | None = None


class BlockRead(BaseModel):
    """Public representation of a block."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    page_id: str
    parent_block_id: str | None
    type: str
    content: dict[str, object]
    position: float
    created_at: datetime
    updated_at: datetime
